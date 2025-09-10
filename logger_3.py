# logger_3.py
import logging
import logging.handlers
import sys
from pathlib import Path


import structlog

class _FallbackSettings:
    LOG_FILE_PATH = "./logs/app.log"
    LOG_LEVEL = "INFO"
    APP_ENVIRONMENT = "locals"
    LOG_ROTATING_FILE_HANDLER = True

settings = _FallbackSettings()

# Logger Basic Config
FORMAT = ('%(asctime)s %(levelname)s [%(name)s] [%(filename)s:%(lineno)d] '
          '- %(message)s')

logging.basicConfig(
    filename=settings.LOG_FILE_PATH,
    level=logging.getLevelName(settings.LOG_LEVEL),
    format=FORMAT,
    force=True
)

# Config Struct Logger
shared_processors = [
    structlog.processors.add_log_level,
    structlog.processors.TimeStamper(fmt="iso"),
]

if settings.APP_ENVIRONMENT == "locals":
    processors = shared_processors + [
        structlog.dev.ConsoleRenderer(),
    ]
else:
    processors = shared_processors + [
        structlog.processors.ExceptionRenderer(),
        structlog.processors.JSONRenderer(),
    ]

structlog.configure(
    processors=processors,
    wrapper_class=structlog.make_filtering_bound_logger(
        logging.getLevelName(settings.LOG_LEVEL)
    ),
)

# Call Root Logger
ROOT_LOGGER = logging.getLogger()
ROOT_LOGGER.level = logging.getLevelName(settings.LOG_LEVEL)

# Create App Logs File Handler
if getattr(settings, "LOG_ROTATING_FILE_HANDLER", False):
    fileHandler = logging.handlers.RotatingFileHandler(
        settings.LOG_FILE_PATH,
        maxBytes=10 * 1024 * 1024,
        backupCount=5
    )
else:
    fileHandler = logging.FileHandler(settings.LOG_FILE_PATH)

fileHandler.setLevel(ROOT_LOGGER.level)
ROOT_LOGGER.addHandler(fileHandler)

# Create Stdout stream handler
streamHandler = logging.StreamHandler(sys.stdout)
streamHandler.setLevel(ROOT_LOGGER.level)
ROOT_LOGGER.addHandler(streamHandler)


# Clear Exiting Loggers
logging.getLogger("uvicorn").handlers.clear()
logging.getLogger("alembic.runtime.migration").handlers.clear()


LOGGER = structlog.get_logger(context="core")
LOGGER.level = logging.getLevelName(settings.LOG_LEVEL)
LOGGER.




