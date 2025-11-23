"""Database initialization script"""

import sys
from app.database import engine, Base
from app.models import Listing, UpdateHistory, SchedulerLog
from app.config import settings


def init_db():
    """Initialize the database by creating all tables"""
    print("Initializing database...")
    print(f"Database URL: {settings.database_url}")

    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        print("✓ Database tables created successfully!")
        print("\nCreated tables:")
        print("  - listings")
        print("  - update_history")
        print("  - scheduler_logs")
        print("\nDatabase is ready to use.")
        return True
    except Exception as e:
        print(f"✗ Error initializing database: {e}")
        return False


if __name__ == "__main__":
    success = init_db()
    sys.exit(0 if success else 1)
