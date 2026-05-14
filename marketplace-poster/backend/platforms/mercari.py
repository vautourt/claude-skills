"""
Mercari adapter using Playwright browser automation.

Required .env keys:
    MERCARI_EMAIL    - Your Mercari login email
    MERCARI_PASSWORD - Your Mercari password

A persistent browser profile is used (MERCARI_PROFILE_DIR) to avoid
repeated logins and reduce friction from bot detection.
"""
import asyncio
import os
from pathlib import Path

from backend.config import settings
from backend.platforms.base import BasePlatform

_CONDITION_MAP = {
    "New": "New",
    "Like New": "Like new",
    "Good": "Good",
    "Fair": "Fair",
    "Poor": "Poor",
}

PROFILE_DIR = os.getenv("MERCARI_PROFILE_DIR", str(Path.home() / ".marketplace_mercari_profile"))


class MercariPlatform(BasePlatform):
    async def post(self, *, title, description, price, condition, category, image_paths):
        if not settings.mercari_email or not settings.mercari_password:
            raise RuntimeError("Mercari credentials not configured (MERCARI_EMAIL / MERCARI_PASSWORD)")

        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch_persistent_context(
                user_data_dir=PROFILE_DIR,
                headless=False,
                args=["--disable-blink-features=AutomationControlled"],
            )
            page = browser.pages[0] if browser.pages else await browser.new_page()

            try:
                await page.goto("https://www.mercari.com/sell/", timeout=60_000)
                await page.wait_for_load_state("networkidle", timeout=30_000)

                # Log in if needed
                if "login" in page.url or "signup" in page.url:
                    await _mercari_login(page, settings.mercari_email, settings.mercari_password)
                    await page.goto("https://www.mercari.com/sell/", timeout=60_000)
                    await page.wait_for_load_state("networkidle", timeout=30_000)

                # Upload images
                if image_paths:
                    file_input = page.locator("input[type='file']").first
                    await file_input.set_input_files(image_paths[:12])
                    await asyncio.sleep(3)

                # Title
                title_input = page.locator("input[name='name'], input[placeholder*='title' i], input[placeholder*='item name' i]").first
                await title_input.fill(title[:40])

                # Description
                desc_input = page.locator("textarea[name='description'], textarea[placeholder*='description' i]").first
                await desc_input.fill(description[:1000])

                # Category — click and search
                cat_btn = page.get_by_text("Select a category").first
                if await cat_btn.is_visible():
                    await cat_btn.click()
                    await asyncio.sleep(1)
                    cat_search = page.locator("input[placeholder*='search' i]").first
                    if await cat_search.is_visible():
                        await cat_search.fill(category)
                        await asyncio.sleep(1)
                        first_option = page.locator("[role='option'], li").first
                        if await first_option.is_visible():
                            await first_option.click()

                # Condition
                cond_label = _CONDITION_MAP.get(condition, "Good")
                cond_btn = page.get_by_text(cond_label, exact=True).first
                if await cond_btn.is_visible():
                    await cond_btn.click()

                # Price
                price_input = page.locator("input[name='price'], input[placeholder*='price' i]").first
                await price_input.fill(str(int(price)))

                # Submit
                submit_btn = page.get_by_role("button", name="List").or_(page.get_by_role("button", name="Submit")).first
                await submit_btn.wait_for(state="visible", timeout=15_000)
                await submit_btn.click()
                await asyncio.sleep(5)

                url = page.url if "mercari.com" in page.url else None
                return {"status": "success", "platform_id": None, "url": url}

            finally:
                await browser.close()


async def _mercari_login(page, email: str, password: str):
    await page.get_by_role("link", name="Log in").click()
    await page.wait_for_load_state("networkidle")
    email_input = page.locator("input[type='email'], input[name='email']").first
    await email_input.fill(email)
    pw_input = page.locator("input[type='password']").first
    await pw_input.fill(password)
    submit = page.get_by_role("button", name="Log in").or_(page.get_by_role("button", name="Sign in")).first
    await submit.click()
    await page.wait_for_load_state("networkidle", timeout=30_000)
