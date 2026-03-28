"""SQLite database utilities for persistence."""
from __future__ import annotations

import os
from pathlib import Path
import aiosqlite


def _default_db_path() -> Path:
    base = Path(__file__).resolve().parent.parent
    return base / "data" / "primemover.db"


def get_db_path() -> Path:
    override = os.getenv("PRIMEMOVER_DB_PATH")
    if override:
        return Path(override)
    return _default_db_path()


async def init_db() -> Path:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(db_path) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                kind TEXT,
                status TEXT,
                progress INTEGER,
                message TEXT,
                created_at REAL,
                updated_at REAL,
                meta TEXT,
                result TEXT,
                error TEXT
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id TEXT PRIMARY KEY,
                type TEXT,
                title TEXT,
                created_at TEXT,
                data TEXT,
                original_code TEXT
            )
            """
        )
        await db.commit()
    return db_path
