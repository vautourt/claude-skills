import aiosqlite
from pathlib import Path
from backend.config import settings

DB_PATH = Path(str(settings.database_url).replace("sqlite+aiosqlite:///", ""))

CREATE_LISTINGS = """
CREATE TABLE IF NOT EXISTS listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    price REAL NOT NULL,
    condition TEXT NOT NULL,
    category TEXT NOT NULL,
    images TEXT NOT NULL,  -- JSON array of file paths
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
)
"""

CREATE_POSTS = """
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL REFERENCES listings(id),
    platform TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',  -- pending | success | failed
    platform_id TEXT,       -- ID returned by the platform
    platform_url TEXT,      -- URL to the live listing
    error TEXT,
    posted_at TEXT,
    UNIQUE(listing_id, platform)
)
"""


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_LISTINGS)
        await db.execute(CREATE_POSTS)
        await db.commit()
