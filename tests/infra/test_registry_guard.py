"""registry_guard——人工字段保全守卫 + 两个管线写入步骤的接线。

意图源: decision 2026-08-20-registry-write-readback-guard（W3② 机械保证：
写 tmp → 读回 → 断言写前非空人工字段逐键不变 → 才允许活文件挪 .old、tmp
上位；失败宁可不写）+ registry_guard.py 模块 docstring。legacy 覆盖好；
_tracker 的 lambda 替换 fatal hack 弃——真 fatal 即 sys.exit。
"""

import logging
from unittest.mock import patch

import pytest
import tomllib

import src.pipeline.card_asset_registry.main as _car_mod
import src.pipeline.tag_registry.main as _tr_mod
from src.infra.logging import ErrorTracker
from src.infra.registry_guard import (
    HumanFieldLoss,
    assert_human_fields_preserved,
)


def _tracker():
    return ErrorTracker(logging.getLogger("test.registry_guard"))


# ── assert_human_fields_preserved ──────────────────────────────────────────

class TestAssertPreserved:
    def test_all_preserved_returns_count(self):
        old = {"199": {"name": "职业", "aliases": ["class"]}}
        new = {"199": {"name": "职业", "aliases": ["class"], "card_count": 5}}
        assert assert_human_fields_preserved(
            old, new, ["name", "aliases", "description"], "t") == 2

    def test_value_loss_raises(self):
        old = {"199": {"name": "职业"}}
        new = {"199": {"name": ""}}
        with pytest.raises(HumanFieldLoss, match="非空值丢失"):
            assert_human_fields_preserved(old, new, ["name"], "t")

    def test_value_changed_raises(self):
        old = {"199": {"name": "职业"}}
        new = {"199": {"name": "职业改"}}
        with pytest.raises(HumanFieldLoss, match="值被改"):
            assert_human_fields_preserved(old, new, ["name"], "t")

    def test_entry_dropped_raises(self):
        old = {"199": {"name": "职业"}, "380": {"name": "指向英雄技能"}}
        new = {"199": {"name": "职业"}}
        with pytest.raises(HumanFieldLoss):
            assert_human_fields_preserved(old, new, ["name"], "t")

    def test_empty_old_values_not_guarded(self):
        """写前为空的字段不进断言——人工新填的值合法出现。"""
        old = {"199": {"name": ""}}
        new = {"199": {"name": "职业"}}
        assert assert_human_fields_preserved(old, new, ["name"], "t") == 1


# ── 写入步骤接线：守卫失败 → fatal 且活文件不动 ────────────────────────────

class TestWriteStepWiring:
    def test_card_asset_write_blocked_on_loss(self, tmp_path):
        store = tmp_path / "card_asset_registry.toml"
        store.write_text(
            '[metadata]\nversion = "1"\n[fields.cost]\ntype = "int"\nname = "费用"\n',
            encoding="utf-8")

        # merge 结果丢了 name（模拟合并 bug）
        fields = {"cost": {"type": "int", "order": 0, "name": ""}}
        with patch.object(_car_mod, "OUTPUT_PATH", str(store)):
            with pytest.raises(SystemExit):
                _car_mod.step6_write(_tracker(), fields, "1", "h")
        # 活文件未动、tmp 已清
        with open(store, "rb") as f:
            assert tomllib.load(f)["fields"]["cost"]["name"] == "费用"
        assert not list(tmp_path.glob("*.tmp"))

    def test_tag_write_blocked_on_loss(self, tmp_path):
        store = tmp_path / "tag_registry.toml"
        store.write_text(
            '[metadata]\nversion = "1"\n[tags.199]\ntype = "enum"\nstatus = "done"\n'
            'name = "职业"\nenum_ref = "TAG_CLASS"\n',
            encoding="utf-8")

        # 再生成结果丢了 enum_ref（人工 triage 字段）
        tags = {"199": {"type": "enum", "status": "done", "first_seen_version": "1",
                        "card_count": 3, "name": "职业"}}
        with patch.object(_tr_mod, "STORE_PATH", str(store)):
            with pytest.raises(SystemExit):
                _tr_mod.step7_write(_tracker(), tags, {}, "1", "h")
        with open(store, "rb") as f:
            assert tomllib.load(f)["tags"]["199"]["enum_ref"] == "TAG_CLASS"
        assert not list(tmp_path.glob("*.tmp"))

    def test_tag_write_passes_and_backs_up(self, tmp_path):
        store = tmp_path / "tag_registry.toml"
        store.write_text(
            '[metadata]\nversion = "0"\n[tags.199]\ntype = "enum"\nstatus = "done"\n'
            'name = "职业"\n',
            encoding="utf-8")

        tags = {"199": {"type": "enum", "status": "done", "first_seen_version": "1",
                        "card_count": 3, "name": "职业"}}
        with patch.object(_tr_mod, "STORE_PATH", str(store)):
            _tr_mod.step7_write(_tracker(), tags, {}, "1", "h")
        with open(store, "rb") as f:
            data = tomllib.load(f)
        assert data["tags"]["199"]["name"] == "职业"
        assert (tmp_path / "tag_registry.old.toml").exists()
