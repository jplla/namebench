"""Scheduled job definitions"""

import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import SchedulerLog
from app.services.listing_service import ListingService
from app.services.update_service import UpdateService
from app.services.relist_service import RelistService

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = AsyncIOScheduler()


async def run_update_job():
    """Scheduled job to update all listings"""
    logger.info("Starting scheduled update job...")
    db: Session = SessionLocal()

    # Create scheduler log entry
    log = SchedulerLog(
        job_name="Auto Update",
        job_type="update",
        started_at=datetime.now()
    )
    db.add(log)
    db.commit()

    try:
        # Get all listings that need updating
        listings = ListingService.get_listings_for_auto_update(db)
        log.listings_processed = len(listings)

        succeeded = 0
        failed = 0
        errors = []

        # Update each listing
        for listing in listings:
            try:
                results = await UpdateService.auto_update_listing(db, listing)
                if results["errors"]:
                    failed += 1
                    errors.extend(results["errors"])
                else:
                    succeeded += 1
            except Exception as e:
                failed += 1
                error_msg = f"Listing {listing.listing_id}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)

        # Update log
        log.completed_at = datetime.now()
        log.listings_succeeded = succeeded
        log.listings_failed = failed
        log.success = failed == 0
        if errors:
            log.error_message = "; ".join(errors[:10])  # Store first 10 errors

        db.commit()

        logger.info(
            f"Update job completed: {succeeded}/{len(listings)} succeeded, {failed} failed"
        )

    except Exception as e:
        log.completed_at = datetime.now()
        log.success = False
        log.error_message = str(e)
        db.commit()
        logger.error(f"Update job failed: {e}")

    finally:
        db.close()


async def run_relist_job():
    """Scheduled job to re-list ended items"""
    logger.info("Starting scheduled re-list job...")
    db: Session = SessionLocal()

    # Create scheduler log entry
    log = SchedulerLog(
        job_name="Auto Re-list",
        job_type="relist",
        started_at=datetime.now()
    )
    db.add(log)
    db.commit()

    try:
        # Run the re-list service
        results = await RelistService.auto_relist_ended_items(db)

        # Update log
        log.completed_at = datetime.now()
        log.listings_processed = results["total"]
        log.listings_succeeded = results["succeeded"]
        log.listings_failed = results["failed"]
        log.success = results["failed"] == 0

        if results["errors"]:
            error_msgs = [f"{e['listing_id']}: {e['error']}" for e in results["errors"][:10]]
            log.error_message = "; ".join(error_msgs)

        db.commit()

        logger.info(
            f"Re-list job completed: {results['succeeded']}/{results['total']} succeeded, "
            f"{results['failed']} failed"
        )

    except Exception as e:
        log.completed_at = datetime.now()
        log.success = False
        log.error_message = str(e)
        db.commit()
        logger.error(f"Re-list job failed: {e}")

    finally:
        db.close()


def start_scheduler():
    """Initialize and start the scheduler"""
    if not settings.enable_scheduler:
        logger.info("Scheduler is disabled in configuration")
        return

    logger.info("Starting scheduler...")

    # Add update job
    scheduler.add_job(
        run_update_job,
        trigger=CronTrigger.from_crontab(settings.update_schedule),
        id="update_job",
        name="Auto Update Listings",
        replace_existing=True
    )
    logger.info(f"Scheduled update job: {settings.update_schedule}")

    # Add re-list job
    scheduler.add_job(
        run_relist_job,
        trigger=CronTrigger.from_crontab(settings.relist_schedule),
        id="relist_job",
        name="Auto Re-list Items",
        replace_existing=True
    )
    logger.info(f"Scheduled re-list job: {settings.relist_schedule}")

    # Start the scheduler
    scheduler.start()
    logger.info("Scheduler started successfully")


def stop_scheduler():
    """Stop the scheduler"""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Scheduler stopped")
