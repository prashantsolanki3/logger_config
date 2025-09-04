"""
Main application demonstrating logging configuration with SQLAlchemy integration.
"""

import time
import logging
from typing import List, Optional, Dict, Any

from sqlalchemy import Column, Integer, String, DateTime, create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
import structlog

from logger import configure_logging


# SQLAlchemy setup
Base = declarative_base()


class User(Base):
    """Example User model for demonstrating SQLAlchemy logging."""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"


class DatabaseManager:
    """Database manager with integrated logging."""
    
    def __init__(self, database_url: str = "sqlite:///./demo.db"):
        self.database_url = database_url
        self.engine = None
        self.SessionLocal = None
        self.app_logger: Optional[logging.Logger] = None
        self.struct_logger: Optional[structlog.stdlib.BoundLogger] = None
        
    def initialize(self, loggers: Dict[str, Any]):
        """Initialize database connection with logging."""
        self.app_logger = loggers["app_logger"]
        self.struct_logger = loggers["struct_logger"]
        
        if self.app_logger:
            self.app_logger.info(f"Initializing database connection: {self.database_url}")
        
        # Create engine with echo=True to see SQL statements in logs
        self.engine = create_engine(
            self.database_url,
            echo=True,  # This will log all SQL statements
            pool_pre_ping=True
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        # Create tables
        Base.metadata.create_all(bind=self.engine)
        if self.app_logger:
            self.app_logger.info("Database tables created successfully")
        
        if self.struct_logger:
            self.struct_logger.info("Database initialized", database_url=self.database_url)
    
    def get_session(self) -> Session:
        """Get a database session."""
        if self.SessionLocal is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        return self.SessionLocal()
    
    def create_user(self, username: str, email: str) -> Optional[User]:
        """Create a new user with logging."""
        session = self.get_session()
        try:
            if self.app_logger:
                self.app_logger.info(f"Creating user: {username}")
            
            user = User(username=username, email=email)
            session.add(user)
            session.commit()
            session.refresh(user)
            
            if self.app_logger:
                self.app_logger.info(f"User created successfully: {user}")
            
            if self.struct_logger:
                self.struct_logger.info(
                    "User created",
                    user_id=user.id,
                    username=username,
                    email=email,
                    action="create_user"
                )
            
            return user
            
        except Exception as e:
            session.rollback()
            if self.app_logger:
                self.app_logger.error(f"Failed to create user {username}: {str(e)}")
            
            if self.struct_logger:
                self.struct_logger.error(
                    "User creation failed",
                    username=username,
                    email=email,
                    error=str(e),
                    action="create_user"
                )
            return None
        finally:
            session.close()
    
    def get_users(self) -> List[User]:
        """Get all users with logging."""
        session = self.get_session()
        try:
            if self.app_logger:
                self.app_logger.debug("Fetching all users from database")
            
            users = session.query(User).all()
            
            if self.app_logger:
                self.app_logger.info(f"Retrieved {len(users)} users from database")
            
            if self.struct_logger:
                self.struct_logger.info(
                    "Users retrieved",
                    count=len(users),
                    action="get_users"
                )
            
            return users
            
        except Exception as e:
            if self.app_logger:
                self.app_logger.error(f"Failed to retrieve users: {str(e)}")
            
            if self.struct_logger:
                self.struct_logger.error(
                    "Failed to retrieve users",
                    error=str(e),
                    action="get_users"
                )
            return []
        finally:
            session.close()
    
    def execute_raw_query(self, query: str):
        """Execute a raw SQL query for demonstration."""
        session = self.get_session()
        try:
            if self.app_logger:
                self.app_logger.info(f"Executing raw query: {query}")
            
            result = session.execute(text(query))
            rows = result.fetchall()
            
            if self.app_logger:
                self.app_logger.info(f"Raw query executed successfully, returned {len(rows)} rows")
            
            if self.struct_logger:
                self.struct_logger.info(
                    "Raw query executed",
                    query=query,
                    row_count=len(rows),
                    action="execute_raw_query"
                )
            
            return rows
            
        except Exception as e:
            if self.app_logger:
                self.app_logger.error(f"Raw query failed: {str(e)}")
            
            if self.struct_logger:
                self.struct_logger.error(
                    "Raw query failed",
                    query=query,
                    error=str(e),
                    action="execute_raw_query"
                )
            return []
        finally:
            session.close()


def demonstrate_application_logging(loggers: dict):
    """Demonstrate various application logging features."""
    app_logger = loggers["app_logger"]
    struct_logger = loggers["struct_logger"]
    
    app_logger.info("=" * 50)
    app_logger.info("STARTING APPLICATION LOGGING DEMONSTRATION")
    app_logger.info("=" * 50)
    
    # Standard logging examples
    app_logger.debug("This is a debug message - detailed information for troubleshooting")
    app_logger.info("This is an info message - general application flow")
    app_logger.warning("This is a warning message - something unexpected happened")
    app_logger.error("This is an error message - an error occurred but the app continues")
    
    # Structured logging examples
    if struct_logger:
        struct_logger.info(
            "User action performed",
            user_id=12345,
            action="login",
            ip_address="192.168.1.100",
            user_agent="Mozilla/5.0...",
            duration_ms=250
        )
        
        struct_logger.warning(
            "Rate limit approaching",
            user_id=12345,
            current_requests=95,
            limit=100,
            window_seconds=60
        )
        
        struct_logger.error(
            "External API call failed",
            api_endpoint="https://api.example.com/users",
            status_code=500,
            retry_count=3,
            error_message="Internal Server Error"
        )
    
    # Simulate some processing with logging
    for i in range(3):
        app_logger.info(f"Processing item {i + 1}/3")
        time.sleep(0.5)  # Simulate work
        
        if struct_logger:
            struct_logger.info(
                "Item processed",
                item_id=i + 1,
                processing_time_ms=500,
                status="completed"
            )
    
    app_logger.info("Application logging demonstration completed")


def demonstrate_sqlalchemy_integration(loggers: dict):
    """Demonstrate SQLAlchemy integration with separate logging."""
    app_logger = loggers["app_logger"]
    struct_logger = loggers["struct_logger"]
    
    app_logger.info("=" * 50)
    app_logger.info("STARTING SQLALCHEMY INTEGRATION DEMONSTRATION")
    app_logger.info("=" * 50)
    
    # Initialize database
    db_manager = DatabaseManager()
    db_manager.initialize(loggers)
    
    # Create some sample users
    sample_users = [
        ("john_doe", "john@example.com"),
        ("jane_smith", "jane@example.com"),
        ("bob_wilson", "bob@example.com"),
    ]
    
    for username, email in sample_users:
        user = db_manager.create_user(username, email)
        if user:
            app_logger.info(f"Successfully created user: {user}")
        else:
            app_logger.error(f"Failed to create user: {username}")
    
    # Retrieve and display users
    users = db_manager.get_users()
    app_logger.info(f"Found {len(users)} users in database:")
    for user in users:
        app_logger.info(f"  - {user}")
    
    # Execute some raw queries to show SQLAlchemy logging
    app_logger.info("Executing raw SQL queries to demonstrate SQLAlchemy logging:")
    
    # Query user count
    db_manager.execute_raw_query("SELECT COUNT(*) as user_count FROM users")
    
    # Query specific user
    db_manager.execute_raw_query("SELECT * FROM users WHERE username = 'john_doe'")
    
    app_logger.info("SQLAlchemy integration demonstration completed")


def main():
    """Main application entry point."""
    print("\n🚀 Starting Logger Configuration Demo Application")
    print("=" * 60)
    
    # Configure logging
    loggers = configure_logging(
        app_log_level="DEBUG",
        sqlalchemy_log_level="INFO",
        enable_structured=True
    )
    
    app_logger = loggers["app_logger"]
    
    try:
        # Demonstrate application logging
        demonstrate_application_logging(loggers)
        
        # Demonstrate SQLAlchemy integration
        demonstrate_sqlalchemy_integration(loggers)
        
        app_logger.info("=" * 50)
        app_logger.info("APPLICATION COMPLETED SUCCESSFULLY")
        app_logger.info("=" * 50)
        
        print("\n✅ Demo completed successfully!")
        print("📁 Check the 'logs' directory for log files:")
        print("   - logs/app.log (application logs)")
        print("   - logs/sqlalchemy.log (database logs)")
        
    except Exception as e:
        app_logger.error(f"Application failed with error: {str(e)}", exc_info=True)
        
        if loggers["struct_logger"]:
            loggers["struct_logger"].error(
                "Application failure",
                error=str(e),
                action="main_execution"
            )
        
        print(f"\n❌ Application failed: {str(e)}")
        raise


if __name__ == "__main__":
    main()