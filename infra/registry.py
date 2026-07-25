"""Cached TOML registry with atomic write-back.

Subclass per config file:

    class TagRegistry(Registry):
        def __init__(self) -> None:
            super().__init__("config/tag_registry.toml")

    reg = TagRegistry()
    reg.data  # lazy-load from disk, cached thereafter
    reg.dirty  # True when in-memory data may differ from disk
    reg.save()  # atomic write-back, clears dirty flag
    reg.reload()  # force re-read from disk
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any


_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Registry:
    """Lazy-loading TOML registry backed by a single file.

    ``.data`` reads the file on first access and caches the result.
    ``.save()`` writes the current in-memory state back to disk atomically.
    ``.reload()`` forces a fresh read (e.g. after an external tool modifies
    the file).

    ``.dirty`` is cleared by ``save()`` and ``reload()``.  Caller is
    responsible for setting it to ``True`` after mutating ``.data`` —
    mutations inside a bare dict are invisible to the Registry.  Typical
    usage::

        reg.data["tags"]["199"]["status"] = "done"
        reg.dirty = True   # tell the Registry something changed
        reg.save()         # write to disk (no-op if not dirty)
    """

    def __init__(self, config_path: str | Path) -> None:
        if isinstance(config_path, str):
            config_path = Path(config_path)
        if not config_path.is_absolute():
            config_path = (_PROJECT_ROOT / config_path).resolve()
        self._path = config_path
        self._data: dict[str, Any] | None = None
        self._mtime: float = 0.0
        self.dirty: bool = False

    # ── public API ──────────────────────────────────────────────────────────

    @property
    def data(self) -> dict[str, Any]:
        """Return the parsed TOML.  Loads from disk on first access."""
        if self._data is None:
            self._load()
        return self._data

    def save(self) -> None:
        """Atomic write-back.  No-op when ``dirty`` is ``False``."""
        if not self.dirty or self._data is None:
            return
        import tomli_w
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        with open(tmp, "wb") as f:
            tomli_w.dump(self._data, f)
        os.replace(str(tmp), str(self._path))
        self._mtime = self._path.stat().st_mtime
        self.dirty = False

    def reload(self) -> None:
        """Force re-read from disk on next ``.data`` access."""
        self._data = None
        self.dirty = False

    # ── internal ────────────────────────────────────────────────────────────

    def _load(self) -> None:
        with open(self._path, "rb") as f:
            self._data = tomllib.load(f)
        self._mtime = self._path.stat().st_mtime
        self.dirty = False
