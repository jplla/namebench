"""Pydantic schemas for API request/response validation"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class ListingBase(BaseModel):
    """Base listing schema"""
    listing_id: str = Field(..., description="eBay listing ID")
    auto_update_price: bool = Field(default=False, description="Enable automatic price updates")
    auto_update_inventory: bool = Field(default=False, description="Enable automatic inventory updates")
    auto_relist: bool = Field(default=False, description="Enable automatic re-listing")
    target_price: Optional[float] = Field(None, description="Target price for updates")
    target_quantity: Optional[int] = Field(None, description="Target quantity for updates")


class ListingCreate(ListingBase):
    """Schema for creating a new tracked listing"""
    pass


class ListingUpdate(BaseModel):
    """Schema for updating a tracked listing"""
    auto_update_price: Optional[bool] = None
    auto_update_inventory: Optional[bool] = None
    auto_relist: Optional[bool] = None
    target_price: Optional[float] = None
    target_quantity: Optional[int] = None


class Listing(ListingBase):
    """Schema for listing response"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: Optional[str] = None
    current_price: Optional[float] = None
    current_quantity: Optional[int] = None
    status: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_synced_at: Optional[datetime] = None


class UpdateHistoryBase(BaseModel):
    """Base update history schema"""
    update_type: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    success: bool
    error_message: Optional[str] = None


class UpdateHistory(UpdateHistoryBase):
    """Schema for update history response"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    listing_id: int
    created_at: datetime


class BulkImportResponse(BaseModel):
    """Response for bulk CSV import"""
    total: int
    created: int
    updated: int
    failed: int
    errors: list[str] = []


class UpdateResponse(BaseModel):
    """Response for manual update operations"""
    success: bool
    message: str
    listing_id: str
    details: Optional[dict] = None


class SchedulerLogResponse(BaseModel):
    """Response for scheduler log"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_name: str
    job_type: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    success: bool
    listings_processed: int
    listings_succeeded: int
    listings_failed: int
    error_message: Optional[str] = None
