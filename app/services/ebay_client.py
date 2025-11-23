"""eBay REST API client wrapper"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import httpx
from app.config import settings

logger = logging.getLogger(__name__)


class EbayClient:
    """Client for interacting with eBay REST APIs"""

    def __init__(self):
        self.app_id = settings.ebay_app_id
        self.cert_id = settings.ebay_cert_id
        self.dev_id = settings.ebay_dev_id
        self.environment = settings.ebay_environment
        self.marketplace = settings.ebay_marketplace
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

        # API Base URLs
        if self.environment == "PRODUCTION":
            self.api_base_url = "https://api.ebay.com"
            self.auth_base_url = "https://api.ebay.com/identity/v1/oauth2/token"
        else:
            self.api_base_url = "https://api.sandbox.ebay.com"
            self.auth_base_url = "https://api.sandbox.ebay.com/identity/v1/oauth2/token"

    async def _get_access_token(self) -> str:
        """Get OAuth 2.0 access token (client credentials flow)"""
        # Check if we have a valid cached token
        if self._access_token and self._token_expires_at:
            if datetime.now() < self._token_expires_at:
                return self._access_token

        # Request new token
        logger.info("Requesting new eBay OAuth token...")

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.auth_base_url,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                auth=(self.app_id, self.cert_id),
                data={
                    "grant_type": "client_credentials",
                    "scope": "https://api.ebay.com/oauth/api_scope"
                }
            )

            if response.status_code != 200:
                logger.error(f"Failed to get OAuth token: {response.text}")
                raise Exception(f"eBay OAuth failed: {response.text}")

            token_data = response.json()
            self._access_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 7200)
            self._token_expires_at = datetime.now() + timedelta(seconds=expires_in - 300)  # 5 min buffer

            logger.info("Successfully obtained OAuth token")
            return self._access_token

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make an authenticated request to eBay API"""
        token = await self._get_access_token()
        url = f"{self.api_base_url}{endpoint}"

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        async with httpx.AsyncClient() as client:
            if method.upper() == "GET":
                response = await client.get(url, headers=headers, params=params)
            elif method.upper() == "POST":
                response = await client.post(url, headers=headers, json=data)
            elif method.upper() == "PUT":
                response = await client.put(url, headers=headers, json=data)
            elif method.upper() == "DELETE":
                response = await client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            # Handle response
            if response.status_code >= 400:
                logger.error(f"eBay API error: {response.status_code} - {response.text}")
                response.raise_for_status()

            return response.json() if response.content else {}

    async def get_item(self, item_id: str) -> Dict[str, Any]:
        """Get item details using Inventory API"""
        try:
            # Using Inventory API for item details
            endpoint = f"/sell/inventory/v1/inventory_item/{item_id}"
            return await self._make_request("GET", endpoint)
        except Exception as e:
            logger.error(f"Error getting item {item_id}: {e}")
            raise

    async def update_price_and_quantity(
        self,
        item_id: str,
        price: Optional[float] = None,
        quantity: Optional[int] = None
    ) -> Dict[str, Any]:
        """Update item price and/or quantity"""
        try:
            # First get current item data
            current_item = await self.get_item(item_id)

            # Prepare update payload
            update_data = current_item.copy()

            if price is not None:
                if "offers" not in update_data:
                    update_data["offers"] = [{}]
                update_data["offers"][0]["price"] = {
                    "value": str(price),
                    "currency": "USD"
                }

            if quantity is not None:
                update_data["availability"] = {
                    "shipToLocationAvailability": {
                        "quantity": quantity
                    }
                }

            # Update the item
            endpoint = f"/sell/inventory/v1/inventory_item/{item_id}"
            return await self._make_request("PUT", endpoint, data=update_data)

        except Exception as e:
            logger.error(f"Error updating item {item_id}: {e}")
            raise

    async def get_listing(self, listing_id: str) -> Dict[str, Any]:
        """Get listing details using Trading API compatibility"""
        try:
            # For active listings, use the Inventory API
            endpoint = f"/sell/inventory/v1/offer/{listing_id}"
            return await self._make_request("GET", endpoint)
        except Exception as e:
            logger.error(f"Error getting listing {listing_id}: {e}")
            raise

    async def relist_item(self, listing_id: str) -> Dict[str, Any]:
        """Re-list an ended item"""
        try:
            # Get the original listing details
            listing_details = await self.get_listing(listing_id)

            # Create a new offer based on the old one
            endpoint = "/sell/inventory/v1/offer"
            new_offer = {
                "sku": listing_details.get("sku"),
                "marketplaceId": self.marketplace,
                "format": listing_details.get("format"),
                "listingPolicies": listing_details.get("listingPolicies"),
                "pricingSummary": listing_details.get("pricingSummary"),
            }

            return await self._make_request("POST", endpoint, data=new_offer)

        except Exception as e:
            logger.error(f"Error re-listing item {listing_id}: {e}")
            raise

    def is_configured(self) -> bool:
        """Check if eBay credentials are configured"""
        return bool(self.app_id and self.cert_id and self.dev_id)


# Global client instance
ebay_client = EbayClient()
