"""Service for managing tracked listings"""

import logging
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import Listing, UpdateHistory
from app.schemas import ListingCreate, ListingUpdate
from app.services.ebay_client import ebay_client

logger = logging.getLogger(__name__)


class ListingService:
    """Service for CRUD operations on listings"""

    @staticmethod
    def get_listing(db: Session, listing_id: int) -> Optional[Listing]:
        """Get a listing by database ID"""
        return db.query(Listing).filter(Listing.id == listing_id).first()

    @staticmethod
    def get_listing_by_ebay_id(db: Session, ebay_listing_id: str) -> Optional[Listing]:
        """Get a listing by eBay listing ID"""
        return db.query(Listing).filter(Listing.listing_id == ebay_listing_id).first()

    @staticmethod
    def get_all_listings(db: Session, skip: int = 0, limit: int = 100) -> List[Listing]:
        """Get all tracked listings"""
        return db.query(Listing).offset(skip).limit(limit).all()

    @staticmethod
    async def create_listing(db: Session, listing_data: ListingCreate) -> Listing:
        """Create a new tracked listing"""
        # Check if listing already exists
        existing = ListingService.get_listing_by_ebay_id(db, listing_data.listing_id)
        if existing:
            raise ValueError(f"Listing {listing_data.listing_id} is already tracked")

        # Fetch current listing details from eBay
        try:
            if ebay_client.is_configured():
                ebay_data = await ebay_client.get_listing(listing_data.listing_id)
                title = ebay_data.get("title")
                current_price = float(ebay_data.get("pricingSummary", {}).get("price", {}).get("value", 0))
                current_quantity = ebay_data.get("availableQuantity", 0)
                status = ebay_data.get("status", "Unknown")
            else:
                logger.warning("eBay client not configured, creating listing without sync")
                title = None
                current_price = None
                current_quantity = None
                status = "Unknown"
        except Exception as e:
            logger.error(f"Error fetching listing from eBay: {e}")
            title = None
            current_price = None
            current_quantity = None
            status = "Unknown"

        # Create the listing
        db_listing = Listing(
            listing_id=listing_data.listing_id,
            title=title,
            current_price=current_price,
            current_quantity=current_quantity,
            status=status,
            auto_update_price=listing_data.auto_update_price,
            auto_update_inventory=listing_data.auto_update_inventory,
            auto_relist=listing_data.auto_relist,
            target_price=listing_data.target_price,
            target_quantity=listing_data.target_quantity,
            last_synced_at=datetime.now() if ebay_client.is_configured() else None
        )

        db.add(db_listing)
        db.commit()
        db.refresh(db_listing)

        logger.info(f"Created tracked listing: {listing_data.listing_id}")
        return db_listing

    @staticmethod
    def update_listing(
        db: Session,
        listing_id: int,
        listing_update: ListingUpdate
    ) -> Optional[Listing]:
        """Update a tracked listing's settings"""
        db_listing = ListingService.get_listing(db, listing_id)
        if not db_listing:
            return None

        # Update fields if provided
        update_data = listing_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_listing, field, value)

        db.commit()
        db.refresh(db_listing)

        logger.info(f"Updated listing {listing_id}")
        return db_listing

    @staticmethod
    def delete_listing(db: Session, listing_id: int) -> bool:
        """Delete a tracked listing"""
        db_listing = ListingService.get_listing(db, listing_id)
        if not db_listing:
            return False

        db.delete(db_listing)
        db.commit()

        logger.info(f"Deleted listing {listing_id}")
        return True

    @staticmethod
    async def sync_listing_from_ebay(db: Session, listing_id: int) -> Optional[Listing]:
        """Sync listing data from eBay"""
        db_listing = ListingService.get_listing(db, listing_id)
        if not db_listing:
            return None

        try:
            ebay_data = await ebay_client.get_listing(db_listing.listing_id)

            # Update listing with current eBay data
            db_listing.title = ebay_data.get("title", db_listing.title)
            db_listing.current_price = float(
                ebay_data.get("pricingSummary", {}).get("price", {}).get("value", 0)
            )
            db_listing.current_quantity = ebay_data.get("availableQuantity", 0)
            db_listing.status = ebay_data.get("status", "Unknown")
            db_listing.last_synced_at = datetime.now()

            db.commit()
            db.refresh(db_listing)

            logger.info(f"Synced listing {listing_id} from eBay")
            return db_listing

        except Exception as e:
            logger.error(f"Error syncing listing {listing_id}: {e}")
            raise

    @staticmethod
    def get_listings_for_auto_update(db: Session) -> List[Listing]:
        """Get all listings that need automatic updates"""
        return db.query(Listing).filter(
            (Listing.auto_update_price == True) | (Listing.auto_update_inventory == True)
        ).all()

    @staticmethod
    def get_listings_for_auto_relist(db: Session) -> List[Listing]:
        """Get all ended listings that need re-listing"""
        return db.query(Listing).filter(
            Listing.auto_relist == True,
            Listing.status.in_(["Ended", "Completed"])
        ).all()
