import logging
import structlog
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import uuid
import azure.identity
import azure.keyvault.secrets
# ###################

FORMAT = '%(asctime)s %(levelname)s [%(name)s] [%(filename)s:%(lineno)d] '
'- %(message)s'

# 1. Configure Python's standard logging
logging.basicConfig(
    level=logging.INFO,
    format=FORMAT,  # structlog handles formatting
    # handlers=[
    #     logging.FileHandler("my_application.log"),  # Log to a file
    #     logging.StreamHandler(),  # Optional: also log to console
    # ],
)

ROOT_LOGGER = logging.getLogger()
ROOT_LOGGER.setLevel(logging.INFO)
ROOT_LOGGER.addHandler(logging.StreamHandler())
ROOT_LOGGER.addHandler(logging.FileHandler("my_application.log"))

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


# Ensure the root logger is initialized and any placeholder loggers are fully created
# by attempting to get them. This is good practice before inspecting loggerDict.
for name in logging.root.manager.loggerDict:
    logging.getLogger(name)

# Get a list of all logger names
logger_names = list(logging.root.manager.loggerDict.keys())

# Get a list of all Logger objects
all_loggers = [logging.getLogger(name) for name in logger_names]

# Print the names of all loggers
print("Names of all defined loggers:")
for name in logger_names:
    print(f"- {name}")

# You can also iterate through the all_loggers list to inspect individual logger objects
# For example, to see their level:
# print("\nLevels of all defined loggers:")
# for logger in all_loggers:
#     print(f"- {logger.name}: {logging.getLevelName(logger.level)}")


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