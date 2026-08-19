"""Lazy-loading TOML file store with atomic write-back.

TomlStore is the base.  Business classes inherit it:

    class TagRegistry(TomlStore):
        def __init__(self) -> None:
            super().__init__("config/tag_registry.toml")

    reg = TagRegistry()
    reg.data     # lazy-load from disk, cached thereafter
    reg.touch()  # mark dirty, defer write (for debounce)
    reg.save()   # atomic write-back, clears dirty flag
    reg.reload() # force re-read from disk
"""

from __future__ import annotations

import os
import tomllib
import tomli_w
from functools import cached_property
from pathlib import Path
from typing import Any

from src.infra.paths import paths


_PROJECT_ROOT = paths.root()


class TomlStore:
    """Lazy-loading TOML registry backed by a single file.

    ``.data`` reads the file on first access and caches the result.
    ``.save()`` writes the current in-memory state back to disk atomically.
    ``.reload()`` forces a fresh read (e.g. after an external tool modifies
    the file).

    ``.dirty`` is cleared by ``save()`` and ``reload()``.  Two write paths:

    - ``.touch()`` then ``.save()`` — debounce-friendly: mark dirty now,
      write later (or let a timer call ``save()``).
    - ``.save()`` alone — immediate write.

    Typical usage::

        reg.data["tags"]["199"]["status"] = "done"
        reg.touch()        # mark dirty, defer write
        ...
        reg.save()         # flush to disk atomically
    """

    def __init__(self, config_path: str | Path) -> None:
        if isinstance(config_path, str):
            config_path = Path(config_path)
        if not config_path.is_absolute():
            config_path = (_PROJECT_ROOT / config_path).resolve()
        self._path = config_path
        self._mtime: float = 0.0
        self.dirty: bool = False

    # ── public API ──────────────────────────────────────────────────────────

    @cached_property
    def data(self) -> dict[str, Any]:
        """Return the parsed TOML.  Loads from disk on first access."""
        data = self._read_file()
        self._mtime = self._path.stat().st_mtime
        self.dirty = False
        return data

    def load(self) -> None:
        """公开入口：触发首次读盘（幂等）。"""
        _ = self.data

    def touch(self) -> None:
        """Mark dirty without writing.  For debounce workflows."""
        self.dirty = True

    def save(self) -> None:
        """Immediate atomic write-back."""
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        with open(tmp, "wb") as f:
            tomli_w.dump(self.data, f)
        os.replace(str(tmp), str(self._path))
        self._mtime = self._path.stat().st_mtime
        self.dirty = False

    def reload(self) -> None:
        """Force re-read from disk on next ``.data`` access."""
        try:
            del self.data
        except AttributeError:
            pass
        self.dirty = False

    # ── internal ────────────────────────────────────────────────────────────

    def _read_file(self) -> dict[str, Any]:
        with open(self._path, "rb") as f:
            return tomllib.load(f)
