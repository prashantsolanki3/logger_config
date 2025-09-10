from logger_3 import ROOT_LOGGER, LOGGER

# Test structlog (configured in logger_3)
struct_logger = LOGGER
struct_logger = struct_logger.
struct_logger.info("Structlog test", user_id=123, action="test")

# Test ROOT_LOGGER from logger_3
ROOT_LOGGER.info("Root logger test")