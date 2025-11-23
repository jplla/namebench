"""Service for updating listings on eBay"""

import logging
from typing import Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import Listing, UpdateHistory
from app.services.ebay_client import ebay_client

logger = logging.getLogger(__name__)


class UpdateService:
    """Service for updating listing prices and inventory"""

    @staticmethod
    async def update_listing_price(
        db: Session,
        listing: Listing,
        new_price: float
    ) -> Tuple[bool, Optional[str]]:
        """Update listing price on eBay"""
        try:
            old_price = listing.current_price

            # Update on eBay
            await ebay_client.update_price_and_quantity(
                listing.listing_id,
                price=new_price
            )

            # Update local record
            listing.current_price = new_price
            listing.last_synced_at = datetime.now()

            # Log the update
            history = UpdateHistory(
                listing_id=listing.id,
                update_type="price_update",
                old_value=str(old_price) if old_price else None,
                new_value=str(new_price),
                success=True
            )
            db.add(history)
            db.commit()

            logger.info(f"Updated price for listing {listing.listing_id}: ${old_price} -> ${new_price}")
            return True, None

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to update price for listing {listing.listing_id}: {error_msg}")

            # Log the failure
            history = UpdateHistory(
                listing_id=listing.id,
                update_type="price_update",
                old_value=str(listing.current_price) if listing.current_price else None,
                new_value=str(new_price),
                success=False,
                error_message=error_msg
            )
            db.add(history)
            db.commit()

            return False, error_msg

    @staticmethod
    async def update_listing_inventory(
        db: Session,
        listing: Listing,
        new_quantity: int
    ) -> Tuple[bool, Optional[str]]:
        """Update listing inventory on eBay"""
        try:
            old_quantity = listing.current_quantity

            # Update on eBay
            await ebay_client.update_price_and_quantity(
                listing.listing_id,
                quantity=new_quantity
            )

            # Update local record
            listing.current_quantity = new_quantity
            listing.last_synced_at = datetime.now()

            # Log the update
            history = UpdateHistory(
                listing_id=listing.id,
                update_type="inventory_update",
                old_value=str(old_quantity) if old_quantity else None,
                new_value=str(new_quantity),
                success=True
            )
            db.add(history)
            db.commit()

            logger.info(f"Updated inventory for listing {listing.listing_id}: {old_quantity} -> {new_quantity}")
            return True, None

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to update inventory for listing {listing.listing_id}: {error_msg}")

            # Log the failure
            history = UpdateHistory(
                listing_id=listing.id,
                update_type="inventory_update",
                old_value=str(listing.current_quantity) if listing.current_quantity else None,
                new_value=str(new_quantity),
                success=False,
                error_message=error_msg
            )
            db.add(history)
            db.commit()

            return False, error_msg

    @staticmethod
    async def auto_update_listing(db: Session, listing: Listing) -> dict:
        """Automatically update a listing based on target values"""
        results = {
            "listing_id": listing.listing_id,
            "price_updated": False,
            "inventory_updated": False,
            "errors": []
        }

        # Update price if enabled and target is set
        if listing.auto_update_price and listing.target_price is not None:
            if listing.current_price != listing.target_price:
                success, error = await UpdateService.update_listing_price(
                    db, listing, listing.target_price
                )
                results["price_updated"] = success
                if error:
                    results["errors"].append(f"Price update failed: {error}")

        # Update inventory if enabled and target is set
        if listing.auto_update_inventory and listing.target_quantity is not None:
            if listing.current_quantity != listing.target_quantity:
                success, error = await UpdateService.update_listing_inventory(
                    db, listing, listing.target_quantity
                )
                results["inventory_updated"] = success
                if error:
                    results["errors"].append(f"Inventory update failed: {error}")

        return results
