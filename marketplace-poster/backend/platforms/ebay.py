"""
eBay Sell API adapter using OAuth 2.0 client credentials + user token.

Docs: https://developer.ebay.com/api-docs/sell/inventory/resources/inventory_item/methods/createOrReplaceInventoryItem
      https://developer.ebay.com/api-docs/sell/inventory/resources/offer/methods/createOffer

Required .env keys:
    EBAY_APP_ID      - Client ID from developer.ebay.com
    EBAY_CERT_ID     - Client Secret
    EBAY_USER_TOKEN  - OAuth user token (generate via eBay OAuth flow)
    EBAY_SANDBOX     - "true" for sandbox, "false" for production
"""
import base64
import uuid

import httpx

from backend.config import settings
from backend.platforms.base import BasePlatform

_CONDITION_MAP = {
    "New": "NEW",
    "Like New": "LIKE_NEW",
    "Good": "USED_EXCELLENT",
    "Fair": "USED_GOOD",
    "Poor": "USED_ACCEPTABLE",
}

_SANDBOX_BASE = "https://api.sandbox.ebay.com"
_PROD_BASE = "https://api.ebay.com"


class EbayPlatform(BasePlatform):
    def __init__(self):
        self.base = _SANDBOX_BASE if settings.ebay_sandbox else _PROD_BASE

    def _auth_header(self) -> str:
        return f"Bearer {settings.ebay_user_token}"

    async def post(self, *, title, description, price, condition, category, image_paths):
        if not settings.ebay_user_token:
            raise RuntimeError("eBay user token not configured (EBAY_USER_TOKEN)")

        sku = uuid.uuid4().hex

        async with httpx.AsyncClient(timeout=30) as client:
            # 1. Create/replace inventory item
            item_payload = {
                "product": {
                    "title": title,
                    "description": description,
                    "imageUrls": [],  # eBay requires hosted URLs; local paths unsupported here
                },
                "condition": _CONDITION_MAP.get(condition, "USED_GOOD"),
                "availability": {
                    "shipToLocationAvailability": {"quantity": 1}
                },
            }

            r = await client.put(
                f"{self.base}/sell/inventory/v1/inventory_item/{sku}",
                json=item_payload,
                headers={"Authorization": self._auth_header(), "Content-Language": "en-US"},
            )
            if r.status_code not in (200, 204):
                raise RuntimeError(f"eBay inventory item error {r.status_code}: {r.text}")

            # 2. Create offer
            offer_payload = {
                "sku": sku,
                "marketplaceId": "EBAY_US",
                "format": "FIXED_PRICE",
                "availableQuantity": 1,
                "categoryId": category if category.isdigit() else "9355",  # fallback to Cell Phones
                "pricingSummary": {"price": {"value": str(price), "currency": "USD"}},
                "listingDescription": description,
                "merchantLocationKey": "default",
            }

            r2 = await client.post(
                f"{self.base}/sell/inventory/v1/offer",
                json=offer_payload,
                headers={"Authorization": self._auth_header(), "Content-Language": "en-US"},
            )
            if r2.status_code != 200:
                raise RuntimeError(f"eBay offer error {r2.status_code}: {r2.text}")

            offer_id = r2.json().get("offerId")

            # 3. Publish offer → creates an active listing
            r3 = await client.post(
                f"{self.base}/sell/inventory/v1/offer/{offer_id}/publish",
                headers={"Authorization": self._auth_header()},
            )
            if r3.status_code != 200:
                raise RuntimeError(f"eBay publish error {r3.status_code}: {r3.text}")

            listing_id = r3.json().get("listingId")
            url = f"https://www.ebay.com/itm/{listing_id}" if listing_id else None

        return {"status": "success", "platform_id": listing_id, "url": url}
