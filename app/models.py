"""SQLAlchemy database models"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Listing(Base):
    """Tracked eBay listing"""
    __tablename__ = "listings"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(String, unique=True, index=True, nullable=False)
    title = Column(String, nullable=True)
    current_price = Column(Float, nullable=True)
    current_quantity = Column(Integer, nullable=True)
    status = Column(String, nullable=True)  # Active, Ended, etc.

    # Automation settings
    auto_update_price = Column(Boolean, default=False)
    auto_update_inventory = Column(Boolean, default=False)
    auto_relist = Column(Boolean, default=False)

    # Target values
    target_price = Column(Float, nullable=True)
    target_quantity = Column(Integer, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_synced_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    history = relationship("UpdateHistory", back_populates="listing", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Listing(id={self.listing_id}, title={self.title})>"


class UpdateHistory(Base):
    """History of updates made to listings"""
    __tablename__ = "update_history"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False)

    # Update details
    update_type = Column(String, nullable=False)  # price_update, inventory_update, relist
    old_value = Column(String, nullable=True)
    new_value = Column(String, nullable=True)
    success = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)

    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    listing = relationship("Listing", back_populates="history")

    def __repr__(self):
        return f"<UpdateHistory(id={self.id}, type={self.update_type}, success={self.success})>"


class SchedulerLog(Base):
    """Log of scheduled job executions"""
    __tablename__ = "scheduler_logs"

    id = Column(Integer, primary_key=True, index=True)
    job_name = Column(String, nullable=False)
    job_type = Column(String, nullable=False)  # update, relist
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    success = Column(Boolean, default=False)
    listings_processed = Column(Integer, default=0)
    listings_succeeded = Column(Integer, default=0)
    listings_failed = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)

    def __repr__(self):
        return f"<SchedulerLog(id={self.id}, job={self.job_name}, success={self.success})>"
