"""
Facebook Marketplace adapter using Playwright browser automation.

Required .env keys:
    FACEBOOK_EMAIL     - Your Facebook login email
    FACEBOOK_PASSWORD  - Your Facebook password

Note: Facebook actively detects automation. Keep a persistent browser
profile (FACEBOOK_PROFILE_DIR) so you only solve CAPTCHA/2FA once.
Set FACEBOOK_PROFILE_DIR in .env to a local directory path.
"""
import asyncio
import os
from pathlib import Path

from backend.config import settings
from backend.platforms.base import BasePlatform

_CATEGORY_MAP = {
    "Electronics": "ELECTRONICS",
    "Clothing": "CLOTHING_SHOES_ACCESSORIES",
    "Furniture": "FURNITURE",
    "Garden": "GARDEN_OUTDOOR",
    "Sporting": "SPORTING_GOODS",
    "Toys": "TOYS_GAMES",
    "Vehicles": "VEHICLES",
    "Books": "BOOKS_MOVIES_MUSIC",
    "Home": "HOME_GARDEN",
}

PROFILE_DIR = os.getenv("FACEBOOK_PROFILE_DIR", str(Path.home() / ".marketplace_fb_profile"))


class FacebookPlatform(BasePlatform):
    async def post(self, *, title, description, price, condition, category, image_paths):
        if not settings.facebook_email or not settings.facebook_password:
            raise RuntimeError("Facebook credentials not configured (FACEBOOK_EMAIL / FACEBOOK_PASSWORD)")

        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch_persistent_context(
                user_data_dir=PROFILE_DIR,
                headless=False,  # set True once session is established
                args=["--disable-blink-features=AutomationControlled"],
            )
            page = browser.pages[0] if browser.pages else await browser.new_page()

            try:
                await page.goto("https://www.facebook.com/marketplace/create/item", timeout=60_000)
                await page.wait_for_load_state("networkidle", timeout=30_000)

                # Log in if redirected to login page
                if "login" in page.url or "checkpoint" in page.url:
                    await _fb_login(page, settings.facebook_email, settings.facebook_password)
                    await page.goto("https://www.facebook.com/marketplace/create/item", timeout=60_000)
                    await page.wait_for_load_state("networkidle", timeout=30_000)

                # Upload photos
                if image_paths:
                    file_input = page.locator("input[type='file']").first
                    await file_input.set_input_files(image_paths[:10])
                    await asyncio.sleep(2)

                # Fill title
                title_field = page.get_by_label("Title")
                await title_field.fill(title[:99])

                # Fill price
                price_field = page.get_by_label("Price")
                await price_field.fill(str(int(price)))

                # Fill category
                cat_field = page.get_by_label("Category")
                await cat_field.click()
                await page.keyboard.type(category[:30])
                await asyncio.sleep(1)
                first_option = page.locator("[role='option']").first
                if await first_option.is_visible():
                    await first_option.click()

                # Condition
                cond_field = page.get_by_label("Condition")
                if await cond_field.is_visible():
                    await cond_field.select_option(label=condition)

                # Description
                desc_field = page.get_by_label("Description")
                await desc_field.fill(description[:9999])

                # Click Next / Publish
                next_btn = page.get_by_role("button", name="Next")
                if await next_btn.is_visible():
                    await next_btn.click()
                    await asyncio.sleep(2)

                publish_btn = page.get_by_role("button", name="Publish")
                await publish_btn.wait_for(state="visible", timeout=15_000)
                await publish_btn.click()
                await asyncio.sleep(5)

                url = page.url if "marketplace" in page.url else None
                return {"status": "success", "platform_id": None, "url": url}

            finally:
                await browser.close()


async def _fb_login(page, email: str, password: str):
    await page.fill("input[name='email']", email)
    await page.fill("input[name='pass']", password)
    await page.click("button[name='login']")
    await page.wait_for_load_state("networkidle", timeout=30_000)
