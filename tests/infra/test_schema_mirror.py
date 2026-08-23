"""schema_mirror——渲染↔解析往返 + 对账逻辑 + 管线挂钩。

意图源: src/infra/schema_mirror.py 模块 docstring 的镜像契约（**文件 ⊆ 库**；
信任模型 = 变更者负责维持，对账为 tripwire；card_asset_data 为动态 DDL 豁免）
+ sql/README.md（对账基准）。legacy 覆盖好；_tracker 的 lambda 替换 fatal hack
弃——真 fatal 即 sys.exit，raises(SystemExit) 可直接捕（pipeline 批判例）。
PG 交互（run/sync 活库对账）经注入隔离，纯函数走真实现。
"""

import logging
from unittest.mock import patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.schema_mirror import (
    parse_table_mirror,
    parse_type_mirror,
    render_table_mirror,
    render_type_mirror,
    verify_mirrors,
)

COLS = [
    {"name": "id", "type": "integer", "nullable": False, "default": None},
    {"name": "label", "type": "locale_text", "nullable": False, "default": None},
]
CONSTRAINTS = {"pk": ["id"], "fks": [("version_id", "version")]}


def _tracker():
    return ErrorTracker(logging.getLogger("test.schema_mirror"))


class TestRoundtrip:
    def test_table_mirror_roundtrip(self):
        text = render_table_mirror("t", COLS, CONSTRAINTS, partitioned=False, dynamic=False)
        name, cols = parse_table_mirror(text)
        assert name == "t"
        assert cols == ["id", "label"]  # 约束行（PRIMARY/FOREIGN KEY）不计列

    def test_type_mirror_roundtrip(self):
        text = render_type_mirror("locale_text", [("enUS", "text"), ("zhCN", "text")])
        name, attrs = parse_type_mirror(text)
        assert name == "locale_text"
        assert attrs == [("enUS", "text"), ("zhCN", "text")]


def _live():
    entry = {"columns": [{"name": "id"}, {"name": "label"}], "partitioned": False}
    return {"t": entry}


class TestVerifyMirrors:
    def test_all_clean(self):
        assert verify_mirrors({"t": ["id", "label"]}, {}, _live(), {}) == []

    def test_missing_column_in_live(self):
        """镜像列不在活库（文件 ⊄ 库）→ 问题报告。"""
        problems = verify_mirrors({"t": ["id", "label", "gone"]}, {}, _live(), {})
        assert any("文件 ⊄ 库" in p for p in problems)

    def test_extra_live_column_needs_dynamic_declaration(self):
        """库多列视为合法漂移的条件：表在 DYNAMIC 集合（card_asset_data）。"""
        live = _live()
        live["t"]["columns"].append({"name": "m_new"})
        problems = verify_mirrors({"t": ["id", "label"]}, {}, live, {})
        assert any("未声明 dynamic-columns" in p for p in problems)

        live_dyn = {"card_asset_data": {"columns": [{"name": "version_id"},
                                                    {"name": "m_extra"}],
                                        "partitioned": True}}
        assert verify_mirrors({"card_asset_data": ["version_id"]}, {}, live_dyn, {}) == []

    def test_unmirrored_live_table(self):
        problems = verify_mirrors({"t": ["id"]}, {}, _live(), {})
        assert any("label" in p or "无镜像" in p for p in problems)

    def test_type_attribute_mismatch(self):
        problems = verify_mirrors(
            {}, {"locale_text": [("enUS", "text")]}, _live(),
            {"locale_text": [("enUS", "text"), ("zhCN", "text")]})
        assert any("复合类型属性集" in p for p in problems)


class TestPipelineHooks:
    def test_precheck_fatal_on_real_drift(self):
        """真实漂移（非缺席）→ 真 fatal（SystemExit）。"""
        from src.infra.schema_mirror import precheck
        drift = ["t1: 活库中不存在该表", "x.y: 镜像列不在活库（文件 ⊄ 库）"]
        with patch("src.infra.schema_mirror.run", return_value=drift):
            with pytest.raises(SystemExit):
                precheck(conn=None, tracker=_tracker())

    def test_precheck_exempts_missing_table(self):
        """bootstrap/step 顺序的表缺席不 fatal（该表由后续 step 建）。"""
        from src.infra.schema_mirror import precheck
        with patch("src.infra.schema_mirror.run",
                   return_value=["later_step_table: 活库中不存在该表"]):
            precheck(conn=None, tracker=_tracker())  # 不应抛

    def test_sync_after_ddl_calls_sync(self):
        from src.infra.schema_mirror import sync_after_ddl
        with patch("src.infra.schema_mirror.sync", return_value=["a.sql"]) as m:
            sync_after_ddl(conn=None, tracker=_tracker())
            m.assert_called_once()
