import asyncio
import json
import uuid
from pathlib import Path
from typing import Optional

import aiofiles
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import settings
from backend.database import get_db, init_db
from backend.schemas import Condition, ListingOut, Platform, PostStatus

app = FastAPI(title="Marketplace Poster")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir)), name="uploads")


@app.on_event("startup")
async def startup():
    await init_db()


@app.get("/")
async def root():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


# ---------------------------------------------------------------------------
# Listings
# ---------------------------------------------------------------------------

@app.post("/api/listings", response_model=ListingOut)
async def create_listing(
    title: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    condition: Condition = Form(...),
    category: str = Form(...),
    platforms: str = Form(...),  # comma-separated platform names
    images: list[UploadFile] = File(default=[]),
):
    platform_list = [p.strip() for p in platforms.split(",") if p.strip()]
    valid_platforms = [p.value for p in Platform]
    for p in platform_list:
        if p not in valid_platforms:
            raise HTTPException(400, f"Unknown platform: {p}")

    # Save uploaded images
    saved_paths: list[str] = []
    for img in images:
        ext = Path(img.filename).suffix if img.filename else ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        dest = settings.upload_dir / filename
        async with aiofiles.open(dest, "wb") as f:
            await f.write(await img.read())
        saved_paths.append(filename)

    images_json = json.dumps(saved_paths)

    db = await get_db()
    try:
        cur = await db.execute(
            """INSERT INTO listings (title, description, price, condition, category, images)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (title, description, price, condition.value, category, images_json),
        )
        listing_id = cur.lastrowid
        await db.commit()

        # Insert pending post rows
        for platform in platform_list:
            await db.execute(
                "INSERT INTO posts (listing_id, platform, status) VALUES (?, ?, 'pending')",
                (listing_id, platform),
            )
        await db.commit()
    finally:
        await db.close()

    # Kick off posting in the background
    asyncio.create_task(
        _post_to_all_platforms(listing_id, title, description, price, condition.value, category, saved_paths, platform_list)
    )

    return await _get_listing(listing_id)


@app.get("/api/listings", response_model=list[ListingOut])
async def list_listings():
    db = await get_db()
    try:
        rows = await db.execute_fetchall("SELECT * FROM listings ORDER BY created_at DESC")
        results = []
        for row in rows:
            results.append(await _build_listing_out(db, dict(row)))
        return results
    finally:
        await db.close()


@app.get("/api/listings/{listing_id}", response_model=ListingOut)
async def get_listing(listing_id: int):
    return await _get_listing(listing_id)


@app.post("/api/listings/{listing_id}/retry")
async def retry_listing(listing_id: int, platform: Optional[str] = None):
    listing = await _get_listing(listing_id)
    db = await get_db()
    try:
        if platform:
            await db.execute(
                "UPDATE posts SET status='pending', error=NULL WHERE listing_id=? AND platform=?",
                (listing_id, platform),
            )
        else:
            await db.execute(
                "UPDATE posts SET status='pending', error=NULL WHERE listing_id=?",
                (listing_id,),
            )
        await db.commit()

        row = await db.execute_fetchall("SELECT * FROM listings WHERE id=?", (listing_id,))
        r = dict(row[0])
    finally:
        await db.close()

    images = json.loads(r["images"])
    platforms_to_retry = [platform] if platform else [p.platform for p in listing.posts if p.status == "failed"]
    asyncio.create_task(
        _post_to_all_platforms(listing_id, r["title"], r["description"], r["price"], r["condition"], r["category"], images, platforms_to_retry)
    )
    return {"ok": True}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

async def _get_listing(listing_id: int) -> ListingOut:
    db = await get_db()
    try:
        rows = await db.execute_fetchall("SELECT * FROM listings WHERE id=?", (listing_id,))
        if not rows:
            raise HTTPException(404, "Listing not found")
        return await _build_listing_out(db, dict(rows[0]))
    finally:
        await db.close()


async def _build_listing_out(db, row: dict) -> ListingOut:
    post_rows = await db.execute_fetchall(
        "SELECT * FROM posts WHERE listing_id=?", (row["id"],)
    )
    posts = [
        PostStatus(
            platform=p["platform"],
            status=p["status"],
            platform_url=p["platform_url"],
            error=p["error"],
        )
        for p in post_rows
    ]
    return ListingOut(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        price=row["price"],
        condition=row["condition"],
        category=row["category"],
        images=json.loads(row["images"]),
        created_at=row["created_at"],
        posts=posts,
    )


async def _post_to_all_platforms(
    listing_id: int,
    title: str,
    description: str,
    price: float,
    condition: str,
    category: str,
    image_filenames: list[str],
    platforms: list[str],
):
    from backend.platforms.ebay import EbayPlatform
    from backend.platforms.facebook import FacebookPlatform
    from backend.platforms.mercari import MercariPlatform

    adapters = {
        "ebay": EbayPlatform(),
        "facebook": FacebookPlatform(),
        "mercari": MercariPlatform(),
    }

    image_paths = [str(settings.upload_dir / f) for f in image_filenames]

    tasks = []
    for platform in platforms:
        adapter = adapters.get(platform)
        if adapter:
            tasks.append(_run_platform(listing_id, platform, adapter, title, description, price, condition, category, image_paths))

    await asyncio.gather(*tasks)


async def _run_platform(listing_id, platform_name, adapter, title, description, price, condition, category, image_paths):
    db = await get_db()
    try:
        result = await adapter.post(
            title=title,
            description=description,
            price=price,
            condition=condition,
            category=category,
            image_paths=image_paths,
        )
        await db.execute(
            """UPDATE posts SET status=?, platform_id=?, platform_url=?, error=NULL, posted_at=datetime('now')
               WHERE listing_id=? AND platform=?""",
            (result["status"], result.get("platform_id"), result.get("url"), listing_id, platform_name),
        )
        await db.commit()
    except Exception as exc:
        await db.execute(
            "UPDATE posts SET status='failed', error=? WHERE listing_id=? AND platform=?",
            (str(exc), listing_id, platform_name),
        )
        await db.commit()
    finally:
        await db.close()
