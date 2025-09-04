# Logger Configuration Demo

A comprehensive Python application demonstrating advanced logging capabilities with UV package management, featuring structured logging, rotating file handlers, and SQLAlchemy integration.

## Features

### 🪵 Comprehensive Logging
- **Multiple Log Handlers**: Console (stdout) streaming and rotating file handlers
- **Structured Logging**: JSON-formatted logs using `structlog` for enhanced searchability
- **Log Separation**: Separate log files for application and SQLAlchemy database operations
- **Rotating Files**: Automatic log rotation to prevent disk space issues

### 🗄️ SQLAlchemy Integration
- **Separate Database Logging**: SQLAlchemy operations logged to dedicated files
- **Configurable Log Levels**: Independent control over application and database log verbosity
- **SQL Query Logging**: Full SQL statement logging for debugging and monitoring

### 📦 Modern Python Tooling
- **UV Package Management**: Fast, modern Python package and environment management
- **Virtual Environment**: Isolated dependencies using UV's built-in venv support
- **Type Hints**: Full type annotations for better code quality

## Project Structure

```
logger_config/
├── logger.py          # Comprehensive logging configuration module
├── main.py           # Main application demonstrating all features
├── logs/             # Generated log files directory
│   ├── app.log       # Application logs (rotating)
│   └── sqlalchemy.log # Database operation logs (rotating)
├── demo.db           # SQLite database (created on first run)
├── pyproject.toml    # UV project configuration
└── README.md         # This file
```

## Installation & Setup

### Prerequisites
- Python 3.11+
- [UV package manager](https://github.com/astral-sh/uv)

### Quick Start

1. **Clone or navigate to the project directory**
   ```bash
   cd /path/to/logger_config
   ```

2. **The project is already initialized with UV**
   - Virtual environment: `.venv/`
   - Dependencies installed: `sqlalchemy`, `structlog`

3. **Run the application**
   ```bash
   uv run python main.py
   ```

## Usage

### Running the Demo Application

The main application (`main.py`) demonstrates all logging features:

```bash
# Using UV (recommended)
uv run python main.py

# Using the virtual environment directly
.venv/bin/python main.py
```

### Using the Logger Configuration

Import and configure logging in your own applications:

```python
from logger import configure_logging

# Initialize with default settings
loggers = configure_logging()

# Access different logger types
app_logger = loggers["app_logger"]          # Standard logger
struct_logger = loggers["struct_logger"]    # Structured logger
sqlalchemy_logger = loggers["sqlalchemy_logger"]  # SQLAlchemy logger

# Standard logging
app_logger.info("Application started")
app_logger.error("Something went wrong")

# Structured logging
struct_logger.info(
    "User action performed",
    user_id=12345,
    action="login",
    ip_address="192.168.1.100"
)
```

### Advanced Configuration

Customize logging behavior:

```python
from logger import configure_logging

loggers = configure_logging(
    app_log_level="DEBUG",           # Application log level
    sqlalchemy_log_level="WARNING",  # SQLAlchemy log level
    enable_structured=True           # Enable/disable structured logging
)
```

## Log Files

### Application Logs (`logs/app.log`)
- Contains all application-level logging
- Includes both standard and structured logs
- Rotates at 10MB with 5 backup files
- Format: `timestamp - logger_name - level - filename:line - message`

Example:
```
2025-09-04 09:59:05 - app - INFO - main.py:199 - Application started
2025-09-04 09:59:05 - app.structured - INFO - main.py:211 - {"user_id": 12345, "action": "login", "event": "User action performed", "timestamp": "2025-09-03T23:59:05.283194Z"}
```

### SQLAlchemy Logs (`logs/sqlalchemy.log`)
- Contains all database operation logs
- Includes SQL queries, connection events, and transaction details
- Rotates at 5MB with 3 backup files
- Format: `timestamp - SQLALCHEMY - level - logger_name - message`

Example:
```
2025-09-04 09:59:06 - SQLALCHEMY - INFO - sqlalchemy.engine.Engine - SELECT * FROM users WHERE username = 'john_doe'
2025-09-04 09:59:06 - SQLALCHEMY - INFO - sqlalchemy.engine.Engine - [generated in 0.00005s] ()
```

## Configuration Options

### Log Levels
- **DEBUG**: Detailed information for troubleshooting
- **INFO**: General application flow information
- **WARNING**: Something unexpected happened
- **ERROR**: An error occurred but application continues
- **CRITICAL**: A serious error occurred

### Structured Logging Fields
Structured logs automatically include:
- `timestamp`: ISO format timestamp
- `level`: Log level
- `logger`: Logger name
- `event`: Human-readable event description
- Custom fields: Any additional context you provide

### SQLAlchemy Logging Control
Fine-tune database logging:
- `sqlalchemy.engine`: SQL statement execution
- `sqlalchemy.pool`: Connection pool events
- `sqlalchemy.dialects`: Database dialect specifics

## Dependencies

- **SQLAlchemy 2.0+**: Modern Python SQL toolkit and ORM
- **structlog**: Structured logging library for Python
- **typing-extensions**: Enhanced type hints support

## Development

### Adding New Features

1. **Extend Logger Configuration** (`logger.py`):
   - Add new handlers
   - Configure additional loggers
   - Modify formatting

2. **Update Main Application** (`main.py`):
   - Add new demonstration features
   - Test logging scenarios

### Testing

Run the application to test all logging features:
```bash
uv run python main.py
```

Check generated log files:
```bash
tail -f logs/app.log        # Monitor application logs
tail -f logs/sqlalchemy.log # Monitor database logs
```

## Best Practices

1. **Use appropriate log levels** for different types of information
2. **Leverage structured logging** for events that need to be searched or analyzed
3. **Separate concerns** by using different loggers for different components
4. **Monitor log file sizes** and adjust rotation settings as needed
5. **Include relevant context** in log messages (user IDs, request IDs, etc.)

## License

This project is provided as an educational example for demonstrating Python logging best practices.