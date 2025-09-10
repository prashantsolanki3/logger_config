"""
Example application demonstrating the enterprise logger_2.py with datadog integration pattern.
This shows how SQLAlchemy logs are completely separated from application logs using enterprise patterns.
"""

import time
import logging
from typing import List, Optional

from sqlalchemy import Column, Integer, String, DateTime, create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.sql import func

# Import our improved logger
from logger_2 import init_logging, get_logger, get_struct_logger


# SQLAlchemy setup
Base = declarative_base()


class Product(Base):
    """Example Product model for demonstrating SQLAlchemy logging separation."""
    __tablename__ = 'products'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    price = Column(String(20), nullable=False)
    category = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}', price='{self.price}')>"


class ProductService:
    """Service class demonstrating application logging vs database logging."""
    
    def __init__(self, database_url: str = "sqlite:///./products.db"):
        self.database_url = database_url
        self.engine = None
        self.SessionLocal = None
        
        # Get loggers - notice we only use application loggers
        self.app_logger = get_logger("product_service")
        self.struct_logger = get_struct_logger("product_service")
        
    def initialize_database(self):
        """Initialize database - SQLAlchemy logs will go to separate file."""
        self.app_logger.info("Initializing product database")
        
        try:
            # Create engine - this will generate SQLAlchemy logs in database.log
            self.engine = create_engine(
                self.database_url,
                echo=True,  # This generates lots of SQL logs - but they go to database.log!
                pool_pre_ping=True
            )
            
            # Create session factory
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
            
            # Create tables - more SQLAlchemy logs
            Base.metadata.create_all(bind=self.engine)
            
            self.app_logger.info("Database initialized successfully")
            
            if self.struct_logger:
                self.struct_logger.info(
                    "Database initialized",
                    database_url=self.database_url,
                    tables_created=["products"]
                )
                
        except Exception as e:
            self.app_logger.error(f"Failed to initialize database: {e}")
            if self.struct_logger:
                self.struct_logger.error("Database initialization failed", error=str(e))
            raise
    
    def get_session(self) -> Session:
        """Get database session."""
        if not self.SessionLocal:
            raise RuntimeError("Database not initialized")
        return self.SessionLocal()
    
    def create_product(self, name: str, price: str, category: str) -> Optional[Product]:
        """Create a new product - demonstrates application vs database logging."""
        
        # Application log - goes to application.log
        self.app_logger.info(f"Creating product: {name} (${price})")
        
        session = self.get_session()
        try:
            # Database operations - SQL logs go to database.log
            product = Product(name=name, price=price, category=category)
            session.add(product)
            session.commit()
            session.refresh(product)
            
            # Application log - goes to application.log
            self.app_logger.info(f"Product created successfully: {product}")
            
            # Structured log - goes to application.log
            if self.struct_logger:
                self.struct_logger.info(
                    "Product created",
                    product_id=product.id,
                    name=name,
                    price=price,
                    category=category,
                    operation="create"
                )
            
            return product
            
        except Exception as e:
            session.rollback()
            
            # Application error log - goes to application.log
            self.app_logger.error(f"Failed to create product '{name}': {e}")
            
            if self.struct_logger:
                self.struct_logger.error(
                    "Product creation failed",
                    name=name,
                    price=price,
                    category=category,
                    error=str(e),
                    operation="create"
                )
            return None
        finally:
            session.close()
    
    def get_products_by_category(self, category: str) -> List[Product]:
        """Get products by category - more database operations."""
        
        self.app_logger.info(f"Fetching products in category: {category}")
        
        session = self.get_session()
        try:
            # Complex query - generates detailed SQL logs in database.log
            products = session.query(Product).filter(
                Product.category == category
            ).order_by(Product.created_at.desc()).all()
            
            self.app_logger.info(f"Found {len(products)} products in category '{category}'")
            
            if self.struct_logger:
                self.struct_logger.info(
                    "Products retrieved",
                    category=category,
                    count=len(products),
                    operation="search"
                )
            
            return products
            
        except Exception as e:
            self.app_logger.error(f"Failed to fetch products for category '{category}': {e}")
            
            if self.struct_logger:
                self.struct_logger.error(
                    "Product search failed",
                    category=category,
                    error=str(e),
                    operation="search"
                )
            return []
        finally:
            session.close()
    
    def get_expensive_products(self, min_price: float) -> List[Product]:
        """Execute raw SQL query - demonstrates raw SQL logging."""
        
        self.app_logger.info(f"Searching for products over ${min_price}")
        
        session = self.get_session()
        try:
            # Raw SQL query - this will be logged in database.log
            result = session.execute(
                text("SELECT * FROM products WHERE CAST(REPLACE(price, '$', '') AS REAL) > :min_price ORDER BY price DESC"),
                {"min_price": min_price}
            )
            
            products = []
            for row in result:
                # Application logic - logged in application.log
                self.app_logger.debug(f"Processing product: {row.name}")
                
                product = Product()
                product.id = row.id
                product.name = row.name
                product.price = row.price
                product.category = row.category
                product.created_at = row.created_at
                products.append(product)
            
            self.app_logger.info(f"Found {len(products)} expensive products (>${min_price})")
            
            if self.struct_logger:
                self.struct_logger.info(
                    "Expensive products query completed",
                    min_price=min_price,
                    results_count=len(products),
                    operation="raw_query"
                )
            
            return products
            
        except Exception as e:
            self.app_logger.error(f"Failed to execute expensive products query: {e}")
            
            if self.struct_logger:
                self.struct_logger.error(
                    "Expensive products query failed",
                    min_price=min_price,
                    error=str(e),
                    operation="raw_query"
                )
            return []
        finally:
            session.close()


def demonstrate_business_logic():
    """Demonstrate application logging separate from database operations."""
    
    # Get application loggers
    app_logger = get_logger("business_logic")
    struct_logger = get_struct_logger("business_logic")
    
    app_logger.info("Starting business logic demonstration")
    
    # Simulate business operations with logging
    operations = ["validate_user", "process_payment", "send_notification", "update_inventory"]
    
    for i, operation in enumerate(operations, 1):
        app_logger.info(f"Executing operation {i}/{len(operations)}: {operation}")
        
        # Simulate processing time
        time.sleep(0.3)
        
        # Structured logging for business events
        if struct_logger:
            struct_logger.info(
                "Business operation completed",
                operation=operation,
                step=i,
                total_steps=len(operations),
                duration_ms=300
            )
        
        app_logger.debug(f"Operation {operation} completed successfully")
    
    app_logger.info("Business logic demonstration completed")


def main():
    """Main application demonstrating strict log separation."""
    
    print("\n" + "="*70)
    print("🚀 ENTERPRISE LOGGER DEMONSTRATION - STRICT LOG SEPARATION")
    print("="*70)
    
    # Initialize logging with enterprise pattern
    loggers = init_logging()
    
    # Get main application logger
    main_logger = get_logger("main")
    main_struct_logger = get_struct_logger("main")
    
    try:
        main_logger.info("Application started - demonstrating log separation")
        
        # Demonstrate business logic logging
        demonstrate_business_logic()
        
        # Initialize product service (this will generate database logs)
        main_logger.info("Initializing product service")
        product_service = ProductService()
        product_service.initialize_database()
        
        # Create sample products (generates both app and database logs)
        sample_products = [
            ("MacBook Pro", "$2999.99", "Electronics"),
            ("Coffee Mug", "$12.99", "Kitchen"),
            ("Gaming Chair", "$299.99", "Furniture"),
            ("Smartphone", "$799.99", "Electronics"),
            ("Book: Python Programming", "$29.99", "Books")
        ]
        
        main_logger.info(f"Creating {len(sample_products)} sample products")
        
        created_products = []
        for name, price, category in sample_products:
            product = product_service.create_product(name, price, category)
            if product:
                created_products.append(product)
                main_logger.debug(f"Added product to inventory: {product}")
        
        main_logger.info(f"Successfully created {len(created_products)} products")
        
        # Demonstrate queries (generates database logs)
        main_logger.info("Demonstrating product queries")
        
        electronics = product_service.get_products_by_category("Electronics")
        main_logger.info(f"Electronics category has {len(electronics)} products")
        
        expensive_products = product_service.get_expensive_products(100.0)
        main_logger.info(f"Found {len(expensive_products)} products over $100")
        
        # Final structured log
        if main_struct_logger:
            main_struct_logger.info(
                "Application completed successfully",
                total_products_created=len(created_products),
                electronics_count=len(electronics),
                expensive_products_count=len(expensive_products),
                demo_status="success"
            )
        
        main_logger.info("=" * 50)
        main_logger.info("APPLICATION COMPLETED SUCCESSFULLY")
        main_logger.info("=" * 50)
        
        print("\n" + "✅ DEMONSTRATION COMPLETED!")
        print("📁 Check the log files:")
        print("   📄 logs/application.log - Contains ONLY application logs")
        print("   🗄️  logs/database.log - Contains ONLY SQLAlchemy/database logs")
        print("\n💡 Notice how:")
        print("   • Application logs are clean and business-focused")
        print("   • Database logs are completely separate")
        print("   • No SQL noise in your application logs!")
        
    except Exception as e:
        main_logger.error(f"Application failed: {e}", exc_info=True)
        
        if main_struct_logger:
            main_struct_logger.error(
                "Application failure",
                error=str(e),
                demo_status="failed"
            )
        
        print(f"\n❌ Application failed: {e}")
        raise


if __name__ == "__main__":
    main()