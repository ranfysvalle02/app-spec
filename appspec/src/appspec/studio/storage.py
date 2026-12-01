"""Persistence for AppSpec Studio generations.

Provides a small async store interface with two implementations:

* :class:`MongoStudioStore` — backed by ``pymongo``'s ``AsyncMongoClient``.
* :class:`MemoryStudioStore` — an in-process fallback used automatically when
  no MongoDB URI is configured or the server is unreachable.

This replaces the previous dependency on ``mdb-engine`` (and its on-disk
monkey-patch of a broken release) with a direct, well-understood driver.
"""

from __future__ import annotations

import abc
import collections
import contextlib
import logging
import os
from datetime import datetime
from typing import Any

try:
    from pymongo import AsyncMongoClient, ReturnDocument
except ImportError:  # pragma: no cover - driver optional for memory mode
    AsyncMongoClient = None  # type: ignore[assignment,misc]
    ReturnDocument = None  # type: ignore[assignment,misc]

log = logging.getLogger("appspec.studio")

_COUNTER_ID = "generation_count"
_GENERATION_TTL_SECONDS = 86400  # 24h

_SUMMARY_FIELDS = (
    "session_id", "prompt", "engine", "stack", "app_name", "slug",
    "entity_count", "endpoint_count", "file_count", "created_at",
)


def _summarize(doc: dict[str, Any]) -> dict[str, Any]:
    """Project a generation document to its list-view summary."""
    summary = {k: doc.get(k) for k in _SUMMARY_FIELDS}
    created = summary.get("created_at")
    if isinstance(created, datetime):
        summary["created_at"] = created.isoformat()
    prompt = summary.get("prompt") or ""
    if len(prompt) > 60:
        summary["prompt"] = prompt[:60] + "..."
    return summary


class StudioStore(abc.ABC):
    """Abstract async persistence interface for the studio."""

    backend: str = "unknown"

    async def connect(self) -> None:  # noqa: B027 - optional hook
        """Establish any connections / ensure indexes."""

    async def close(self) -> None:  # noqa: B027 - optional hook
        """Release resources."""

    @abc.abstractmethod
    async def ready(self) -> bool:
        """Return True when the backend is reachable."""

    @abc.abstractmethod
    async def save_generation(self, doc: dict[str, Any]) -> None:
        ...

    @abc.abstractmethod
    async def get_generation(self, session_id: str) -> dict[str, Any] | None:
        ...

    @abc.abstractmethod
    async def list_generations(self, limit: int = 50) -> list[dict[str, Any]]:
        ...

    @abc.abstractmethod
    async def get_generation_count(self) -> int:
        ...

    @abc.abstractmethod
    async def increment_generation_count(self) -> int:
        ...


class MemoryStudioStore(StudioStore):
    """Bounded in-process store — zero external dependencies."""

    backend = "memory"

    def __init__(self, max_generations: int = 200) -> None:
        self._max = max_generations
        self._docs: collections.OrderedDict[str, dict[str, Any]] = collections.OrderedDict()
        self._count = 0

    async def ready(self) -> bool:
        return True

    async def save_generation(self, doc: dict[str, Any]) -> None:
        sid = doc.get("session_id")
        if not sid:
            return
        self._docs[sid] = dict(doc)
        self._docs.move_to_end(sid)
        while len(self._docs) > self._max:
            self._docs.popitem(last=False)

    async def get_generation(self, session_id: str) -> dict[str, Any] | None:
        doc = self._docs.get(session_id)
        return dict(doc) if doc else None

    async def list_generations(self, limit: int = 50) -> list[dict[str, Any]]:
        docs = sorted(
            self._docs.values(),
            key=lambda d: d.get("created_at") or datetime.min,
            reverse=True,
        )
        return [_summarize(d) for d in docs[:limit]]

    async def get_generation_count(self) -> int:
        return self._count

    async def increment_generation_count(self) -> int:
        self._count += 1
        return self._count


class MongoStudioStore(StudioStore):
    """MongoDB-backed store using ``AsyncMongoClient``."""

    backend = "mongodb"

    def __init__(self, uri: str, db_name: str = "appspec_studio") -> None:
        if AsyncMongoClient is None:
            raise ImportError(
                "MongoDB support requires pymongo>=4.16. "
                "Install with: pip install appspec[mongodb]"
            )
        self._uri = uri
        self._db_name = db_name
        self._client: Any = None
        self._db: Any = None

    async def connect(self) -> None:
        self._client = AsyncMongoClient(self._uri, serverSelectionTimeoutMS=3000)
        self._db = self._client[self._db_name]
        # Fail fast so callers can fall back to the in-memory store.
        await self._client.admin.command("ping")
        await self._ensure_indexes()

    async def _ensure_indexes(self) -> None:
        gens = self._db.generations
        await gens.create_index([("created_at", -1)], name="created_at_sort")
        await gens.create_index(
            [("slug", 1), ("created_at", -1)], name="slug_time_idx"
        )
        await gens.create_index("session_id", name="session_id_idx", unique=True)
        await gens.create_index(
            "created_at",
            name="ttl_24h",
            expireAfterSeconds=_GENERATION_TTL_SECONDS,
        )

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()

    async def ready(self) -> bool:
        try:
            await self._db.generations.find_one({}, {"_id": 1})
            return True
        except Exception:  # noqa: BLE001 - health probe catches any driver error
            return False

    async def save_generation(self, doc: dict[str, Any]) -> None:
        await self._db.generations.insert_one(doc)

    async def get_generation(self, session_id: str) -> dict[str, Any] | None:
        return await self._db.generations.find_one({"session_id": session_id})

    async def list_generations(self, limit: int = 50) -> list[dict[str, Any]]:
        projection = dict.fromkeys(_SUMMARY_FIELDS, 1)
        projection["_id"] = 0
        cursor = (
            self._db.generations.find({}, projection)
            .sort("created_at", -1)
            .limit(limit)
        )
        docs = await cursor.to_list(limit)
        return [_summarize(d) for d in docs]

    async def get_generation_count(self) -> int:
        doc = await self._db.counters.find_one({"_id": _COUNTER_ID})
        return doc.get("value", 0) if doc else 0

    async def increment_generation_count(self) -> int:
        doc = await self._db.counters.find_one_and_update(
            {"_id": _COUNTER_ID},
            {"$inc": {"value": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return doc["value"]


def _resolve_uri(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    for var in ("APPSPEC_MONGODB_URI", "MONGODB_URI"):
        value = os.environ.get(var)
        if value:
            return value
    return None


async def init_store(uri: str | None = None) -> StudioStore:
    """Create and connect the best available store.

    Attempts MongoDB when a URI is configured; on any connection failure (or
    when no URI is set) transparently falls back to the in-memory store so the
    studio always starts.
    """
    resolved = _resolve_uri(uri)
    db_name = os.environ.get("MDB_DB_NAME", "appspec_studio")

    if resolved and AsyncMongoClient is not None:
        store = MongoStudioStore(resolved, db_name=db_name)
        try:
            await store.connect()
            log.info("Studio store: MongoDB (%s)", db_name)
            return store
        except Exception as exc:  # noqa: BLE001 - any failure → memory fallback
            log.warning(
                "Studio store: MongoDB unavailable (%s) — using in-memory store",
                str(exc)[:120],
            )
            with contextlib.suppress(Exception):
                await store.close()

    log.info("Studio store: in-memory (no MongoDB URI configured)")
    return MemoryStudioStore()
