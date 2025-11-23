"""Service for re-listing ended items"""

import logging
from typing import Tuple, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import Listing, UpdateHistory
from app.services.ebay_client import ebay_client

logger = logging.getLogger(__name__)


class RelistService:
    """Service for re-listing ended eBay items"""

    @staticmethod
    async def relist_item(db: Session, listing: Listing) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Re-list an ended item on eBay

        Returns:
            Tuple of (success, error_message, new_listing_id)
        """
        try:
            # Check if listing is ended
            if listing.status not in ["Ended", "Completed"]:
                return False, f"Listing {listing.listing_id} is not ended (status: {listing.status})", None

            # Re-list on eBay
            result = await ebay_client.relist_item(listing.listing_id)
            new_listing_id = result.get("offerId")

            if not new_listing_id:
                raise Exception("No new listing ID returned from eBay")

            # Update the listing record with new ID
            old_listing_id = listing.listing_id
            listing.listing_id = new_listing_id
            listing.status = "Active"
            listing.last_synced_at = datetime.now()

            # Log the re-list
            history = UpdateHistory(
                listing_id=listing.id,
                update_type="relist",
                old_value=old_listing_id,
                new_value=new_listing_id,
                success=True
            )
            db.add(history)
            db.commit()

            logger.info(f"Re-listed item {old_listing_id} as {new_listing_id}")
            return True, None, new_listing_id

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to re-list item {listing.listing_id}: {error_msg}")

            # Log the failure
            history = UpdateHistory(
                listing_id=listing.id,
                update_type="relist",
                old_value=listing.listing_id,
                new_value=None,
                success=False,
                error_message=error_msg
            )
            db.add(history)
            db.commit()

            return False, error_msg, None

    @staticmethod
    async def auto_relist_ended_items(db: Session) -> dict:
        """
        Automatically re-list all ended items that have auto_relist enabled

        Returns:
            Dictionary with summary of results
        """
        from app.services.listing_service import ListingService

        listings = ListingService.get_listings_for_auto_relist(db)

        results = {
            "total": len(listings),
            "succeeded": 0,
            "failed": 0,
            "errors": []
        }

        for listing in listings:
            success, error, new_id = await RelistService.relist_item(db, listing)
            if success:
                results["succeeded"] += 1
            else:
                results["failed"] += 1
                results["errors"].append({
                    "listing_id": listing.listing_id,
                    "error": error
                })

        logger.info(
            f"Auto re-list completed: {results['succeeded']}/{results['total']} succeeded, "
            f"{results['failed']} failed"
        )

        return results
