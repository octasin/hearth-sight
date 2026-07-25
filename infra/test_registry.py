"""Tests for cached TOML Registry."""

import shutil
import tomllib
from pathlib import Path

import pytest

from src.infra.registry import Registry


@pytest.fixture
def test_path(tmp_path: Path) -> Path:
    """Copy the backup tag_registry so tests operate on a disposable file."""
    src = Path("config/tag_registry - 副本.toml")
    dst = tmp_path / "test.toml"
    shutil.copy(src, dst)
    return dst


@pytest.fixture
def reg(test_path: Path) -> Registry:
    return Registry(test_path)


class TestRegistry:
    def test_lazy_load(self, reg):
        assert reg._data is None
        reg.data
        assert reg._data is not None

    def test_cache_hit(self, reg):
        d1 = reg.data
        d2 = reg.data
        assert d1 is d2

    def test_dirty_false_after_load(self, reg):
        reg.data
        assert not reg.dirty

    def test_save_persists_changes(self, reg, test_path):
        reg.data["tags"]["199"]["name"] = "TEST_SAVE"
        reg.dirty = True
        reg.save()

        with open(test_path, "rb") as f:
            on_disk = tomllib.load(f)
        assert on_disk["tags"]["199"]["name"] == "TEST_SAVE"
        assert not reg.dirty

    def test_save_skips_when_clean(self, reg, test_path):
        reg.data  # load
        reg.dirty = False
        mtime = test_path.stat().st_mtime
        reg.save()
        assert test_path.stat().st_mtime == mtime

    def test_save_skips_when_data_is_none(self, reg, test_path):
        """Safety: save() before any load is a no-op."""
        mtime = test_path.stat().st_mtime
        reg.dirty = True  # edge: dirty but no data loaded
        reg.save()
        assert test_path.stat().st_mtime == mtime

    def test_reload_clears_cache(self, reg):
        d1 = reg.data
        reg.reload()
        assert reg._data is None
        assert not reg.dirty
        d2 = reg.data
        assert d2 is not d1  # fresh load
        assert d2["tags"]["199"]["name"] == d1["tags"]["199"]["name"]  # but same content

    def test_reload_picks_up_external_changes(self, reg, test_path):
        """Simulate pipeline writing the file externally."""
        reg.data  # load

        # External write (outside Registry)
        import tomli_w
        tmp = test_path.with_suffix(test_path.suffix + ".tmp")
        with open(tmp, "wb") as f:
            import copy
            altered = copy.deepcopy(reg.data)
            altered["tags"]["199"]["name"] = "EXTERNAL"
            tomli_w.dump(altered, f)
        import os
        os.replace(str(tmp), str(test_path))

        reg.reload()
        assert reg.data["tags"]["199"]["name"] == "EXTERNAL"
