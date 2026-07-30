"""CardRecordCache — LRU cache for latest-version CardRecord instances.

Each `get()` checks whether the latest version has changed (single-row PG query);
if so the entire cache is invalidated.  Eviction is LRU via OrderedDict.
"""

import threading
from collections import OrderedDict

from src.infra.pg import pool_connection
from .record import CardRecord


class CardRecordCache:
    """Thread-safe LRU cache holding CardRecord for the latest version."""

    def __init__(self, maxsize: int = 500) -> None:
        self._maxsize = maxsize
        self._lock = threading.Lock()
        self._records: OrderedDict[int, CardRecord] = OrderedDict()
        self._latest_version_id: int | None = None

    # ── version gate ──

    @staticmethod
    def _query_latest_version_id() -> int | None:
        with pool_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT MAX(id) FROM version")
            row = cur.fetchone()
            return row[0] if row else None

    # ── public API ──

    def get(self, dbf_id: int) -> CardRecord:
        """Return (possibly cached) CardRecord for *latest* version.

        Checks whether MAX(version.id) changed since the last call; if it did
        the entire cache is dropped before the lookup.
        """
        current_version = self._query_latest_version_id()
        if current_version is None:
            raise RuntimeError("No versions in database")

        # Fast path: read from cache under lock
        with self._lock:
            if self._latest_version_id != current_version:
                self._records.clear()
                self._latest_version_id = current_version

            if dbf_id in self._records:
                self._records.move_to_end(dbf_id)
                return self._records[dbf_id]

        # Slow path: create + eager-load CardRecord via pool (PG I/O outside lock)
        from src.infra.pg import _pool

        conn = _pool.getconn()
        try:
            record = CardRecord(dbf_id, current_version, conn=conn)
            # Eager-load commonly-used properties so cached records never need a connection
            record.raw_tags
            record.asset
            record.card_text
            record.set_id
            record.version_name
            record.first_seen_version
            record._conn = None
        finally:
            _pool.putconn(conn)

        with self._lock:
            # Another thread may have created the same record while we were waiting
            if dbf_id in self._records:
                self._records.move_to_end(dbf_id)
                return self._records[dbf_id]

            # Evict oldest (front of OrderedDict) if at capacity
            while len(self._records) >= self._maxsize:
                self._records.popitem(last=False)

            self._records[dbf_id] = record
            return record

    def invalidate(self) -> None:
        """Force-clear the cache (e.g. called after pipeline completes)."""
        with self._lock:
            self._records.clear()
            self._latest_version_id = None

    def __len__(self) -> int:
        with self._lock:
            return len(self._records)


# Module-level singleton — shared across all API handlers
latest_cache = CardRecordCache()
