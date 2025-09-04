"""
Logger configuration module with structured logging, rotating file handler,
and stdout streaming capabilities.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import structlog


# Create logs directory if it doesn't exist
LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(exist_ok=True)

# Log file paths
APP_LOG_FILE = LOGS_DIR / "app.log"
SQLALCHEMY_LOG_FILE = LOGS_DIR / "sqlalchemy.log"


def setup_standard_logging() -> None:
    """Configure standard Python logging with both stdout and rotating file handlers."""
    
    # Create formatters
    console_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Remove existing handlers to avoid duplicates
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler for stdout
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # Rotating file handler for application logs
    file_handler = logging.handlers.RotatingFileHandler(
        APP_LOG_FILE,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)


def setup_sqlalchemy_logging() -> None:
    """Configure separate logging for SQLAlchemy with its own rotating file handler."""
    
    # SQLAlchemy logger configuration
    sqlalchemy_logger = logging.getLogger("sqlalchemy")
    sqlalchemy_logger.setLevel(logging.INFO)
    
    # Prevent SQLAlchemy logs from propagating to root logger
    sqlalchemy_logger.propagate = False
    
    # Create formatter for SQLAlchemy logs
    sqlalchemy_formatter = logging.Formatter(
        "%(asctime)s - SQLALCHEMY - %(levelname)s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Console handler for SQLAlchemy (optional, can be commented out)
    sqlalchemy_console_handler = logging.StreamHandler(sys.stdout)
    sqlalchemy_console_handler.setLevel(logging.WARNING)  # Only show warnings/errors on console
    sqlalchemy_console_handler.setFormatter(sqlalchemy_formatter)
    sqlalchemy_logger.addHandler(sqlalchemy_console_handler)
    
    # Rotating file handler for SQLAlchemy logs
    sqlalchemy_file_handler = logging.handlers.RotatingFileHandler(
        SQLALCHEMY_LOG_FILE,
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=3
    )
    sqlalchemy_file_handler.setLevel(logging.DEBUG)
    sqlalchemy_file_handler.setFormatter(sqlalchemy_formatter)
    sqlalchemy_logger.addHandler(sqlalchemy_file_handler)
    
    # Configure specific SQLAlchemy loggers
    logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.dialects").setLevel(logging.WARNING)


def setup_structured_logging() -> None:
    """Configure structlog for structured logging with JSON output."""
    
    # Configure structlog
    structlog.configure(
        processors=[
            # Add timestamp
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            # JSON serializer for structured output
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> logging.Logger:
    """Get a configured logger instance."""
    return logging.getLogger(name)


def get_struct_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a configured structured logger instance."""
    return structlog.get_logger(name)


def configure_logging(
    app_log_level: str = "INFO",
    sqlalchemy_log_level: str = "INFO",
    enable_structured: bool = True
) -> Dict[str, Any]:
    """
    Configure all logging components.
    
    Args:
        app_log_level: Log level for application logs ("DEBUG", "INFO", "WARNING", "ERROR")
        sqlalchemy_log_level: Log level for SQLAlchemy logs
        enable_structured: Whether to enable structured logging
    
    Returns:
        Dictionary with logger instances
    """
    
    # Setup standard logging
    setup_standard_logging()
    
    # Setup SQLAlchemy logging
    setup_sqlalchemy_logging()
    
    # Setup structured logging if enabled
    if enable_structured:
        setup_structured_logging()
    
    # Set log levels
    logging.getLogger().setLevel(getattr(logging, app_log_level.upper()))
    logging.getLogger("sqlalchemy").setLevel(getattr(logging, sqlalchemy_log_level.upper()))
    
    # Return configured loggers
    loggers = {
        "app_logger": get_logger("app"),
        "struct_logger": get_struct_logger("app.structured") if enable_structured else None,
        "sqlalchemy_logger": get_logger("sqlalchemy")
    }
    
    # Log configuration success
    app_logger = loggers["app_logger"]
    app_logger.info("Logging configuration completed successfully")
    app_logger.info(f"Application logs: {APP_LOG_FILE}")
    app_logger.info(f"SQLAlchemy logs: {SQLALCHEMY_LOG_FILE}")
    
    return loggers


# Convenience function for quick setup
def init_logging() -> Dict[str, Any]:
    """Initialize logging with default configuration."""
    return configure_logging()


if __name__ == "__main__":
    # Test the logging configuration
    loggers = init_logging()
    
    app_logger = loggers["app_logger"]
    struct_logger = loggers["struct_logger"]
    
    # Test different log levels
    app_logger.debug("This is a debug message")
    app_logger.info("This is an info message")
    app_logger.warning("This is a warning message")
    app_logger.error("This is an error message")
    
    # Test structured logging
    if struct_logger:
        struct_logger.info("Structured log entry", user_id=123, action="test")
        struct_logger.error("Structured error", error_code=500, module="logger_test")
    
    print("Logging test completed. Check the logs directory for output files.")