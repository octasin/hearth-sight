"""TomlStore——lazy-load 缓存、save/touch/reload 生命周期。

意图源: docs/specs/web/infra/toml_store/spec.md（被测模块物理在
src/server/infra/toml_store.py，测试位置随 legacy 原位）。cached_property
语义经 __dict__ 探针验证（无公开 API 可观察）。
"""

import tomllib
from pathlib import Path

import pytest
import tomli_w

from src.server.infra.toml_store import TomlStore


def _write_toml(path: Path, data: dict) -> None:
    with open(path, "wb") as f:
        tomli_w.dump(data, f)


@pytest.fixture
def toml_path(tmp_path: Path) -> Path:
    p = tmp_path / "test.toml"
    _write_toml(p, {"key": "value"})
    return p


@pytest.fixture
def store(toml_path: Path) -> TomlStore:
    return TomlStore(toml_path)


class TestDataLoading:
    def test_lazy_load_on_first_access(self, store):
        assert "data" not in store.__dict__
        store.data
        assert "data" in store.__dict__

    def test_cache_hit_same_instance(self, store):
        d1 = store.data
        d2 = store.data
        assert d1 is d2

    def test_dirty_false_after_load(self, store):
        store.data
        assert not store.dirty


class TestSave:
    def test_save_persists_changes(self, store, toml_path):
        store.data["key"] = "changed"
        store.save()

        with open(toml_path, "rb") as f:
            on_disk = tomllib.load(f)
        assert on_disk["key"] == "changed"
        assert not store.dirty

    def test_save_always_writes_even_when_clean(self, store, toml_path):
        """save 恒写不做 dirty 检查——clean 时也落盘。"""
        store.data["key"] = "still_changed_in_memory"
        store.data
        store.save()
        with open(toml_path, "rb") as f:
            assert tomllib.load(f)["key"] == "still_changed_in_memory"
        assert not store.dirty

    def test_save_clears_dirty(self, store):
        store.data
        store.touch()
        assert store.dirty
        store.save()
        assert not store.dirty

    def test_save_triggers_load_when_unaccessed(self, store, toml_path):
        """未访问过 data 时 save 先加载再写（touch 后 save 不丢原内容）。"""
        store.touch()
        store.save()
        with open(toml_path, "rb") as f:
            on_disk = tomllib.load(f)
        assert on_disk["key"] == "value"


class TestTouch:
    def test_touch_sets_dirty_without_writing(self, store, toml_path):
        store.data
        mtime_before = toml_path.stat().st_mtime
        store.touch()
        assert store.dirty
        assert toml_path.stat().st_mtime == mtime_before

    def test_touch_then_save(self, store, toml_path):
        store.data["key"] = "touched"
        store.touch()
        store.save()
        with open(toml_path, "rb") as f:
            on_disk = tomllib.load(f)
        assert on_disk["key"] == "touched"
        assert not store.dirty


class TestReload:
    def test_reload_invalidates_cache(self, store):
        d1 = store.data
        store.reload()
        assert "data" not in store.__dict__
        assert not store.dirty
        d2 = store.data
        assert d2 is not d1

    def test_reload_picks_up_external_changes(self, store, toml_path):
        store.data
        _write_toml(toml_path, {"key": "external"})
        store.reload()
        assert store.data["key"] == "external"

    def test_reload_when_not_loaded(self, store):
        """未加载时 reload 不应抛异常。"""
        store.reload()
        store.data
