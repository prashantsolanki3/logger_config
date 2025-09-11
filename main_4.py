import logging
import structlog
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import uuid
import azure.identity
import azure.keyvault.secrets
import alembic
import llama_index

from llama_index.core import (
    Document,
    DocumentSummaryIndex,
    SimpleDirectoryReader,
    VectorStoreIndex,
    get_response_synthesizer
)
from llama_index.llms.azure_openai import AzureOpenAI
# ###################

FORMAT = '%(asctime)s %(levelname)s [%(name)s] [%(filename)s:%(lineno)d] - %(message)s'

# 1. Configure Python's standard logging - root logger setup
logging.basicConfig(
    level=logging.DEBUG,  # Set to DEBUG to capture all levels
    format=FORMAT,
    handlers=[
        logging.FileHandler("my_application.log"),  # Log to file
        logging.StreamHandler(),  # Also log to console
    ],
    force=True  # Force reconfiguration of root logger
)

# Get the root logger and ensure it's properly configured
ROOT_LOGGER = logging.getLogger()
ROOT_LOGGER.setLevel(logging.DEBUG)

# Configure all existing and future loggers to use root logger settings
logging.getLogger().setLevel(logging.DEBUG)

# Set specific third-party loggers to appropriate levels (these are now suppressed via propagate=False)
# The level settings below won't affect the log file since propagation is disabled,
# but they can still be useful for debugging if you temporarily enable propagation
# logging.getLogger('sqlalchemy').setLevel(logging.WARNING)
# logging.getLogger('duckdb').setLevel(logging.INFO)
# logging.getLogger('urllib3').setLevel(logging.WARNING)
# logging.getLogger('alembic').setLevel(logging.INFO)
# logging.getLogger('llama_index').setLevel(logging.INFO)
# logging.getLogger('openai').setLevel(logging.WARNING)
# logging.getLogger('httpx').setLevel(logging.WARNING)

# 2. Configure structlog
structlog.configure(
    processors=[
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    # cache_logger_on_first_use=True,
)

# 3. Wrap the standard logging handler with structlog's formatter
# formatter = structlog.stdlib.ProcessorFormatter(
#     processor=structlog.processors.JSONRenderer(),  # Or JSONRenderer for JSON output
#     foreign_pre_chain=[
#         structlog.stdlib.add_logger_name,
#         structlog.stdlib.add_log_level,
#     ],
# )


# Get a structlog logger
log = structlog.get_logger("core")


import sys
import pkgutil
import importlib.util

def is_application_logger(logger_name: str) -> bool:
    """
    Dynamically determine if a logger belongs to application code or dependencies.
    Returns True for application loggers, False for dependency loggers.
    """
    # Extract the top-level module name
    module_name = logger_name.split('.')[0]
    
    # Single method: Check if module is installed in site-packages/virtual environment or stdlib
    try:
        spec = importlib.util.find_spec(module_name)
        if spec:
            # Check origin (regular modules) or submodule_search_locations (namespace packages)
            paths_to_check = []
            if spec.origin:
                paths_to_check.append(spec.origin)
            if hasattr(spec, 'submodule_search_locations') and spec.submodule_search_locations:
                paths_to_check.extend(spec.submodule_search_locations)
            
            # Check if any path indicates it's a dependency
            for path in paths_to_check:
                if any(path_part in path for path_part in 
                      ['site-packages', 'dist-packages', '.venv', 'venv', 'conda', 
                       'python3.11', 'python3.12', 'python3.10', 'lib/python']):
                    return False  # It's a dependency
            
            # If we have paths but none match dependency patterns, it's application code
            return True
        else:
            # No spec found, likely application code
            return True
    except Exception:
        # If we can't determine, treat as application to be safe
        return True

# Ensure the root logger is initialized and any placeholder loggers are fully created
# by attempting to get them. This is good practice before inspecting loggerDict.
for name in logging.root.manager.loggerDict:
    logger = logging.getLogger(name)
    
    # Dynamically determine if this is an application logger or dependency logger
    is_app_logger = is_application_logger(name)
    
    if is_app_logger:
        # Enable propagation for application loggers
        logger.propagate = True
        print(f"Application logger (propagating): {name}")
    else:
        # Disable propagation for dependency loggers
        logger.propagate = False
        print(f"Dependency logger (suppressed): {name}")
    
    # Remove any handlers that might bypass the root logger
    if logger.handlers:
        print(f"Logger '{name}' has {len(logger.handlers)} handlers - clearing them to use root logger")
        logger.handlers.clear()

# Get a list of all logger names
logger_names = list(logging.root.manager.loggerDict.keys())

# Print the names of all loggers and their configuration
print("Names of all defined loggers:")
for name in logger_names:
    logger = logging.getLogger(name)
    print(f"- {name}: level={logging.getLevelName(logger.level)}, propagate={logger.propagate}, handlers={len(logger.handlers)}")

print(f"\nRoot logger handlers: {len(ROOT_LOGGER.handlers)}")
for i, handler in enumerate(ROOT_LOGGER.handlers):
    print(f"  Handler {i}: {type(handler).__name__}")

# Test logging from different sources
print("\n=== Testing different logger sources ===")
test_logger = logging.getLogger("test.module")
test_logger.info("This is a test message from test.module logger")

azure_logger = logging.getLogger("azure.core")
azure_logger.info("This is a test message from azure.core logger")

sqlalchemy_logger = logging.getLogger("sqlalchemy.engine")
sqlalchemy_logger.warning("This is a test message from sqlalchemy.engine logger")

# Test Azure Key Vault logging (without actually connecting)
print("\n=== Testing Azure Key Vault logger behavior ===")
try:
    # This will create Azure logger entries for demonstration
    from azure.identity import DefaultAzureCredential
    from azure.keyvault.secrets import SecretClient
    
    # This will generate some Azure logging activity even if it fails to connect
    azure_kv_logger = logging.getLogger("azure.keyvault.secrets")
    azure_kv_logger.info("Azure Key Vault logger test - this will appear in the root logger file")
    
    print("Azure Key Vault logging test completed - check the log file!")
except Exception as e:
    logging.getLogger("azure.test").error(f"Azure test failed (expected): {e}")
    
print("=== End of logger tests ===\n")


# ###################
# 4. SQLAlchemy + DuckDB setup
Base = declarative_base()

class LogEntry(Base):
    __tablename__ = 'log_entries'
    
    id = Column(String, primary_key=True)  # Use string ID instead of auto-increment
    message = Column(String)
    level = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)

# Create DuckDB in-memory engine (following working sample pattern)
engine = create_engine("duckdb:///:memory:", echo=False)
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

# Log messages
log.info("Application started", version="1.0")
log.warning("Something potentially problematic occurred", event_id="1234")

# 5. Database operations with logging
session = Session()
try:
    # Insert a log entry with UUID as primary key
    entry_id = str(uuid.uuid4())
    new_entry = LogEntry(id=entry_id, message="Application initialized", level="INFO")
    session.add(new_entry)
    session.commit()
    log.info("Database entry created", entry_id=new_entry.id)
    
    # Query log entries
    entries = session.query(LogEntry).all()
    log.info("Retrieved log entries from database", count=len(entries))
    
    for entry in entries:
        log.debug("Log entry", id=entry.id, message=entry.message, level=entry.level)
        
except Exception as e:
    log.error("Database operation failed", error=str(e))
    session.rollback()
finally:
    session.close()
    log.info("Database session closed")