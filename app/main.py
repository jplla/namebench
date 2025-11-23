"""Main FastAPI application entry point"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.routes import router
from app.scheduler.jobs import start_scheduler, stop_scheduler

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting eBay Listing Automation Service...")
    logger.info(f"Environment: {settings.ebay_environment}")
    logger.info(f"Marketplace: {settings.ebay_marketplace}")

    if not settings.has_ebay_credentials:
        logger.warning(
            "⚠️  eBay API credentials not configured! "
            "Please set EBAY_APP_ID, EBAY_CERT_ID, and EBAY_DEV_ID in .env file"
        )

    # Start the scheduler
    start_scheduler()

    yield

    # Shutdown
    logger.info("Shutting down...")
    stop_scheduler()


# Create FastAPI app
app = FastAPI(
    title="eBay Listing Automation",
    description="Automated eBay listing management with price updates, inventory sync, and auto re-listing",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server on {settings.api_host}:{settings.api_port}")
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level=settings.log_level.lower()
    )
