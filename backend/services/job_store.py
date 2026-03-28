"""SQLite-backed job store for async analysis."""
from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import Any, Dict, Optional

import aiosqlite

from services.db import get_db_path


class JobStore:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._db_path = get_db_path()

    async def create(self, kind: str, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        job_id = str(uuid.uuid4())
        now = time.time()
        job = {
            "id": job_id,
            "kind": kind,
            "status": "queued",
            "progress": 0,
            "message": "Queued",
            "created_at": now,
            "updated_at": now,
            "meta": meta or {},
            "result": None,
            "error": None,
        }
        async with self._lock:
            async with aiosqlite.connect(self._db_path) as db:
                await db.execute(
                    """
                    INSERT INTO jobs (
                        id, kind, status, progress, message, created_at, updated_at, meta, result, error
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job_id,
                        kind,
                        job["status"],
                        job["progress"],
                        job["message"],
                        now,
                        now,
                        json.dumps(job["meta"]),
                        None,
                        None,
                    ),
                )
                await db.commit()
        return job

    async def update(self, job_id: str, **fields: Any) -> None:
        if not fields:
            return
        fields["updated_at"] = time.time()

        # Serialize JSON fields
        if "meta" in fields and fields["meta"] is not None:
            fields["meta"] = json.dumps(fields["meta"])
        if "result" in fields and fields["result"] is not None:
            fields["result"] = json.dumps(fields["result"])

        columns = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [job_id]

        async with self._lock:
            async with aiosqlite.connect(self._db_path) as db:
                await db.execute(f"UPDATE jobs SET {columns} WHERE id = ?", values)
                await db.commit()

    async def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        async with aiosqlite.connect(self._db_path) as db:
            cursor = await db.execute(
                """
                SELECT id, kind, status, progress, message, created_at, updated_at, meta, result, error
                FROM jobs WHERE id = ?
                """,
                (job_id,),
            )
            row = await cursor.fetchone()
            await cursor.close()

        if not row:
            return None

        meta = json.loads(row[7]) if row[7] else {}
        result = json.loads(row[8]) if row[8] else None
        return {
            "id": row[0],
            "kind": row[1],
            "status": row[2],
            "progress": row[3],
            "message": row[4],
            "created_at": row[5],
            "updated_at": row[6],
            "meta": meta,
            "result": result,
            "error": row[9],
        }


job_store = JobStore()
