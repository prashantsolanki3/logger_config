"""
Logger configuration module following enterprise pattern with datadog integration,
structured logging, and strict separation between application and SQLAlchemy logs.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import structlog
# Note: In production, you would add datadog imports:
# from datadog import initialize, statsd
# import ddtrace.patch

# Create logs directory if it doesn't exist
LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(exist_ok=True)

# Configuration settings (in production this would come from settings.py)
class Settings:
    APP_NAME = "logger_config"
    APP_VERSION = "1.0.0"
    APP_ENVIRONMENT = "development"
    LOG_LEVEL = "INFO"
    CORS_ALLOW_ORIGINS = ["*"]

settings = Settings()

# Log format pattern matching the diff
FORMAT = ('%(asctime)s %(levelname)s [%(name)s] [%(filename)s:%(lineno)d] '
          '[dd.service=%(dd.service)s dd.env=%(dd.env)s dd.version=%(dd.version)s dd.trace_id=%(dd.trace_id)s dd.span_id=%(dd.span_id)s] '
          '%(message)s')

def setup_logging():
    """Configure logging with datadog integration pattern."""
    
    # In production, enable datadog tracing:
    # ddtrace.patch(logging=True)
    
    # Configure structured logging processors
    shared_processors = [
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso")
    ]
    
    # Basic configuration for development
    logging.basicConfig(
        filename='/var/app/log/stdout.log' if Path('/var/app/log').exists() else 'logs/stdout.log',
        level=getattr(logging, settings.LOG_LEVEL),
        format=FORMAT,
        force=True
    )
    
    # Configure structlog
    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

def configure_application_loggers():
    """Configure application-specific loggers with separation."""
    
    # Clear existing handlers to avoid duplication
    logging.getLogger("uvicorn").handlers.clear()
    logging.getLogger("alembic.runtime.migration").handlers.clear()
    logging.getLogger("sqlalchemy.engine").setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # Get core logger
    LOGGER = structlog.get_logger(context="core")
    LOGGER.level = getattr(logging, settings.LOG_LEVEL)
    
    # Create File Handler for application logs
    fileHandler = logging.FileHandler('/var/app/log/stdout.log' if Path('/var/app/log').exists() else 'logs/application.log')
    fileHandler.setLevel(getattr(logging, settings.LOG_LEVEL))
    LOGGER.addHandler(fileHandler)
    
    # Call Root Logger  
    ROOT_LOGGER = logging.getLogger()
    ROOT_LOGGER.addHandler(fileHandler)
    
    return LOGGER

def configure_sqlalchemy_logging():
    """Configure SQLAlchemy logging to separate file."""
    
    # Configure SQLAlchemy loggers to separate file
    sqlalchemy_formatter = logging.Formatter(
        "%(asctime)s - SQLALCHEMY - %(levelname)s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # SQLAlchemy file handler
    sqlalchemy_file_handler = logging.handlers.RotatingFileHandler(
        LOGS_DIR / "database.log",
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=3
    )
    sqlalchemy_file_handler.setLevel(logging.DEBUG)
    sqlalchemy_file_handler.setFormatter(sqlalchemy_formatter)
    
    # Configure SQLAlchemy loggers
    sqlalchemy_logger = logging.getLogger("sqlalchemy")
    sqlalchemy_logger.setLevel(logging.INFO)
    sqlalchemy_logger.propagate = False  # Prevent propagation to root
    sqlalchemy_logger.addHandler(sqlalchemy_file_handler)
    
    # Configure engine logger specifically
    engine_logger = logging.getLogger("sqlalchemy.engine")
    engine_logger.setLevel(logging.INFO)
    engine_logger.propagate = False
    engine_logger.addHandler(sqlalchemy_file_handler)
    
    return sqlalchemy_logger


def init_logging():
    """Initialize complete logging setup following enterprise pattern."""
    
    # Setup basic logging configuration
    setup_logging()
    
    # Configure application loggers
    app_logger = configure_application_loggers()
    
    # Configure SQLAlchemy logging separation
    sqlalchemy_logger = configure_sqlalchemy_logging()
    
    # Log initialization info
    app_logger.info(
        {
            "message": f"Starting {settings.APP_NAME}",
            "version": settings.APP_VERSION,
            "cors_allow_origins": settings.CORS_ALLOW_ORIGINS,
        }
    )
    
    return {
        "app": app_logger,
        "sqlalchemy": sqlalchemy_logger,
        "struct": structlog.get_logger("app.structured")
    }

def get_logger(name: str = "app") -> logging.Logger:
    """Get an application logger instance."""
    return logging.getLogger(f"app.{name}" if name != "app" else "app")

def get_struct_logger(name: str = "app") -> Optional[structlog.stdlib.BoundLogger]:
    """Get a structured logger instance."""
    try:
        return structlog.get_logger(f"app.{name}" if name != "app" else "app.structured")
    except Exception:
        return None


if __name__ == "__main__":
    # Test the improved logging configuration following enterprise pattern
    loggers = init_logging()
    
    app_logger = loggers["app"]
    struct_logger = loggers["struct"]
    
    # Test application logging
    app_logger.debug("This is a debug message from application")
    app_logger.info("Application is starting up")
    app_logger.warning("This is a warning from application")
    app_logger.error("This is an error from application")
    
    # Test structured logging
    if struct_logger:
        struct_logger.info("User logged in", user_id=123, session_id="abc123")
        struct_logger.error("Database connection failed", error_code=500, retry_count=3)
    
    # Test that SQLAlchemy logs don't appear in application logs
    sqlalchemy_test_logger = logging.getLogger("sqlalchemy.engine")
    sqlalchemy_test_logger.info("This SQLAlchemy log should NOT appear in application.log")
    
    print("\n" + "="*60)
    print("LOGGING TEST COMPLETED")
    print("="*60)
    print("📄 Check logs/application.log - should contain ONLY application logs")
    print("🗄️ Check logs/database.log - should contain ONLY SQLAlchemy logs")
    print("="*60)