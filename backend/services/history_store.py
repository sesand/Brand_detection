"""SQLite-backed review history store."""
from __future__ import annotations

import json
import time
import uuid
from typing import Any, Dict, List, Optional

import aiosqlite

from services.db import get_db_path


class HistoryStore:
    def __init__(self) -> None:
        self._db_path = get_db_path()

    async def save(
        self,
        entry_type: str,
        title: str,
        data: Dict[str, Any],
        original_code: Optional[str] = None,
        entry_id: Optional[str] = None,
        created_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        entry_id = entry_id or str(uuid.uuid4())
        created_at = created_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        record = {
            "id": entry_id,
            "type": entry_type,
            "title": title,
            "createdAt": created_at,
            "data": data,
            "originalCode": original_code,
        }

        async with aiosqlite.connect(self._db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO reviews (
                    id, type, title, created_at, data, original_code
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record["id"],
                    record["type"],
                    record["title"],
                    record["createdAt"],
                    json.dumps(data),
                    record["originalCode"],
                ),
            )
            await db.commit()

        return record

    async def list(self, limit: int = 50) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self._db_path) as db:
            cursor = await db.execute(
                """
                SELECT id, type, title, created_at, data, original_code
                FROM reviews
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            )
            rows = await cursor.fetchall()
            await cursor.close()

        results: List[Dict[str, Any]] = []
        for row in rows:
            results.append(
                {
                    "id": row[0],
                    "type": row[1],
                    "title": row[2],
                    "createdAt": row[3],
                    "data": json.loads(row[4]) if row[4] else {},
                    "originalCode": row[5],
                }
            )
        return results

    async def clear(self) -> None:
        async with aiosqlite.connect(self._db_path) as db:
            await db.execute("DELETE FROM reviews")
            await db.commit()


history_store = HistoryStore()
