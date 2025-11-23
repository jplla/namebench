"""API route handlers"""

import logging
import io
import csv
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app import schemas
from app.services.listing_service import ListingService
from app.services.update_service import UpdateService
from app.services.relist_service import RelistService
from app.models import UpdateHistory

logger = logging.getLogger(__name__)

router = APIRouter()


# Health check
@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "eBay Listing Automation"}


# Listing endpoints
@router.get("/api/listings", response_model=List[schemas.Listing])
async def get_listings(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all tracked listings"""
    listings = ListingService.get_all_listings(db, skip=skip, limit=limit)
    return listings


@router.get("/api/listings/{listing_id}", response_model=schemas.Listing)
async def get_listing(listing_id: int, db: Session = Depends(get_db)):
    """Get a specific listing"""
    listing = ListingService.get_listing(db, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return listing


@router.post("/api/listings", response_model=schemas.Listing, status_code=201)
async def create_listing(listing: schemas.ListingCreate, db: Session = Depends(get_db)):
    """Add a new listing to track"""
    try:
        return await ListingService.create_listing(db, listing)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating listing: {e}")
        raise HTTPException(status_code=500, detail="Failed to create listing")


@router.put("/api/listings/{listing_id}", response_model=schemas.Listing)
async def update_listing(
    listing_id: int,
    listing_update: schemas.ListingUpdate,
    db: Session = Depends(get_db)
):
    """Update a tracked listing's settings"""
    listing = ListingService.update_listing(db, listing_id, listing_update)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return listing


@router.delete("/api/listings/{listing_id}", status_code=204)
async def delete_listing(listing_id: int, db: Session = Depends(get_db)):
    """Remove a listing from tracking"""
    success = ListingService.delete_listing(db, listing_id)
    if not success:
        raise HTTPException(status_code=404, detail="Listing not found")


@router.post("/api/listings/{listing_id}/sync", response_model=schemas.Listing)
async def sync_listing(listing_id: int, db: Session = Depends(get_db)):
    """Sync listing data from eBay"""
    try:
        listing = await ListingService.sync_listing_from_ebay(db, listing_id)
        if not listing:
            raise HTTPException(status_code=404, detail="Listing not found")
        return listing
    except Exception as e:
        logger.error(f"Error syncing listing: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to sync listing: {str(e)}")


@router.post("/api/listings/{listing_id}/update", response_model=schemas.UpdateResponse)
async def manual_update(listing_id: int, db: Session = Depends(get_db)):
    """Manually trigger update for a listing"""
    listing = ListingService.get_listing(db, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    try:
        results = await UpdateService.auto_update_listing(db, listing)
        success = results["price_updated"] or results["inventory_updated"]
        message = "Update completed"
        if results["errors"]:
            message += f" with errors: {', '.join(results['errors'])}"

        return schemas.UpdateResponse(
            success=success,
            message=message,
            listing_id=listing.listing_id,
            details=results
        )
    except Exception as e:
        logger.error(f"Error updating listing: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update listing: {str(e)}")


@router.post("/api/listings/{listing_id}/relist", response_model=schemas.UpdateResponse)
async def manual_relist(listing_id: int, db: Session = Depends(get_db)):
    """Manually trigger re-list for a listing"""
    listing = ListingService.get_listing(db, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    try:
        success, error, new_id = await RelistService.relist_item(db, listing)
        message = f"Re-listed as {new_id}" if success else f"Re-list failed: {error}"

        return schemas.UpdateResponse(
            success=success,
            message=message,
            listing_id=new_id if new_id else listing.listing_id,
            details={"old_id": listing.listing_id, "new_id": new_id}
        )
    except Exception as e:
        logger.error(f"Error re-listing: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to re-list: {str(e)}")


@router.get("/api/listings/{listing_id}/history", response_model=List[schemas.UpdateHistory])
async def get_listing_history(listing_id: int, db: Session = Depends(get_db)):
    """Get update history for a listing"""
    listing = ListingService.get_listing(db, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    history = db.query(UpdateHistory).filter(
        UpdateHistory.listing_id == listing.id
    ).order_by(UpdateHistory.created_at.desc()).all()

    return history


# Bulk operations
@router.post("/api/listings/import", response_model=schemas.BulkImportResponse)
async def import_listings(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Import listings from CSV file"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")

    try:
        contents = await file.read()
        csv_file = io.StringIO(contents.decode('utf-8'))
        reader = csv.DictReader(csv_file)

        results = {
            "total": 0,
            "created": 0,
            "updated": 0,
            "failed": 0,
            "errors": []
        }

        for row in reader:
            results["total"] += 1
            try:
                # Parse CSV row
                listing_data = schemas.ListingCreate(
                    listing_id=row["listing_id"],
                    auto_update_price=row.get("auto_update_price", "false").lower() == "true",
                    auto_update_inventory=row.get("auto_update_inventory", "false").lower() == "true",
                    auto_relist=row.get("auto_relist", "false").lower() == "true",
                    target_price=float(row["target_price"]) if row.get("target_price") else None,
                    target_quantity=int(row["target_quantity"]) if row.get("target_quantity") else None,
                )

                # Check if exists
                existing = ListingService.get_listing_by_ebay_id(db, listing_data.listing_id)
                if existing:
                    # Update existing
                    update_data = schemas.ListingUpdate(
                        auto_update_price=listing_data.auto_update_price,
                        auto_update_inventory=listing_data.auto_update_inventory,
                        auto_relist=listing_data.auto_relist,
                        target_price=listing_data.target_price,
                        target_quantity=listing_data.target_quantity,
                    )
                    ListingService.update_listing(db, existing.id, update_data)
                    results["updated"] += 1
                else:
                    # Create new
                    await ListingService.create_listing(db, listing_data)
                    results["created"] += 1

            except Exception as e:
                results["failed"] += 1
                results["errors"].append(f"Row {results['total']}: {str(e)}")
                logger.error(f"Error importing row {results['total']}: {e}")

        return results

    except Exception as e:
        logger.error(f"Error importing CSV: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to import CSV: {str(e)}")


@router.get("/api/listings/export")
async def export_listings(db: Session = Depends(get_db)):
    """Export all listings to CSV"""
    listings = ListingService.get_all_listings(db, skip=0, limit=10000)

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow([
        "listing_id", "title", "current_price", "current_quantity", "status",
        "auto_update_price", "auto_update_inventory", "auto_relist",
        "target_price", "target_quantity", "last_synced_at"
    ])

    # Write data
    for listing in listings:
        writer.writerow([
            listing.listing_id,
            listing.title,
            listing.current_price,
            listing.current_quantity,
            listing.status,
            listing.auto_update_price,
            listing.auto_update_inventory,
            listing.auto_relist,
            listing.target_price,
            listing.target_quantity,
            listing.last_synced_at.isoformat() if listing.last_synced_at else ""
        ])

    # Return as downloadable file
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=listings_export.csv"}
    )
