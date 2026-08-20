"""schema_mirror 纯函数单测（渲染↔解析往返 + 对账逻辑；PG 交互靠活库对账验证）。"""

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


def test_table_mirror_roundtrip():
    text = render_table_mirror("t", COLS, CONSTRAINTS, partitioned=False, dynamic=False)
    name, cols = parse_table_mirror(text)
    assert name == "t"
    assert cols == ["id", "label"]  # 约束行（PRIMARY/FOREIGN KEY）不计列


def test_type_mirror_roundtrip():
    text = render_type_mirror("locale_text", [("enUS", "text"), ("zhCN", "text")])
    name, attrs = parse_type_mirror(text)
    assert name == "locale_text"
    assert attrs == [("enUS", "text"), ("zhCN", "text")]


def _live():
    entry = {"columns": [{"name": "id"}, {"name": "label"}], "partitioned": False}
    return {"t": entry}


def test_verify_all_clean():
    assert verify_mirrors({"t": ["id", "label"]}, {}, _live(), {}) == []


def test_verify_missing_column():
    problems = verify_mirrors({"t": ["id", "label", "gone"]}, {}, _live(), {})
    assert any("文件 ⊄ 库" in p for p in problems)


def test_verify_extra_column_needs_dynamic():
    live = _live()
    live["t"]["columns"].append({"name": "m_new"})
    problems = verify_mirrors({"t": ["id", "label"]}, {}, live, {})
    assert any("未声明 dynamic-columns" in p for p in problems)
    # card_asset_data 在 DYNAMIC 集合内则豁免——通过名字集合验证逻辑分支
    from src.infra import schema_mirror as vs
    live_dyn = {"card_asset_data": {"columns": [{"name": "version_id"}, {"name": "m_extra"}],
                                    "partitioned": True}}
    assert verify_mirrors({"card_asset_data": ["version_id"]}, {}, live_dyn, {}) == []


def test_verify_unmirrored_live_table():
    problems = verify_mirrors({"t": ["id"]}, {}, _live(), {})
    assert any("label" in p or "无镜像" in p for p in problems)


def test_verify_type_mismatch():
    problems = verify_mirrors({}, {"locale_text": [("enUS", "text")]}, _live(),
                              {"locale_text": [("enUS", "text"), ("zhCN", "text")]})
    assert any("复合类型属性集" in p for p in problems)


# ── 管线挂钩 ────────────────────────────────────────────────────────────────

def _tracker(fatal_raises=False):
    import logging as _logging
    from unittest.mock import MagicMock
    from src.infra.logging import ErrorTracker
    t = ErrorTracker(_logging.getLogger("test"))
    if fatal_raises:
        t.fatal = lambda *a, **kw: (_ for _ in ()).throw(SystemExit(9))
    return t


def test_precheck_fatal_on_real_drift():
    from unittest.mock import patch
    from src.infra.schema_mirror import precheck
    drift = ["t1: 活库中不存在该表", "x.y: 镜像列不在活库（文件 ⊄ 库）"]
    with patch("src.infra.schema_mirror.run", return_value=drift):
        import pytest as _pytest
        with _pytest.raises(SystemExit):
            precheck(conn=None, tracker=_tracker(fatal_raises=True))


def test_precheck_exempts_missing_table():
    from unittest.mock import patch
    from src.infra.schema_mirror import precheck
    with patch("src.infra.schema_mirror.run",
               return_value=["later_step_table: 活库中不存在该表"]):
        precheck(conn=None, tracker=_tracker())  # bootstrap/step 顺序缺席不 fatal


def test_sync_after_ddl_calls_sync():
    from unittest.mock import patch
    from src.infra.schema_mirror import sync_after_ddl
    with patch("src.infra.schema_mirror.sync", return_value=["a.sql"]) as m:
        sync_after_ddl(conn=None, tracker=_tracker())
        m.assert_called_once()
