"""意图源: docs/specs/pipeline/card_asset_data/spec.md（类型推断 fatal 规则/迁移语义/set 归属解析/两表两事务+提交后对账/幂等自愈）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.locale_text import LOCALES
from src.infra.dbf import dbf
from src.pipeline.card_asset_data.main import (
    _clean_card,
    _create_table,
    _ensure_indexes,
    _migrate_table,
    get_dbf_value,
    infer_field_type,
    normalize_pg_type,
    resolve_set_id,
    step_check_complete,
    step_get_version,
    step_parse_set_timing,
    step_write,
)


def _conn(cur=None):
    conn = MagicMock()
    if cur is not None:
        conn.cursor.return_value.__enter__.return_value = cur
    return conn


def _sample(data_list):
    return list(enumerate(data_list))


# --- infer_field_type（spec：locale_text 判据严格、未知类型 fatal） ---


def test_infer_locale_text(tracker):
    data = {"m_name": {loc: f"v_{loc}" for loc in LOCALES}}
    assert infer_field_type("m_name", _sample([data]), tracker) == "locale_text"


def test_infer_locale_dict_incomplete_fatal(tracker):
    with pytest.raises(SystemExit):
        infer_field_type("m_name", _sample([{"m_name": {"enUS": "hello"}}]), tracker)


def test_infer_locale_dict_extra_keys_fatal(tracker):
    d = {loc: f"v_{loc}" for loc in LOCALES}
    d["not_a_locale"] = "x"
    with pytest.raises(SystemExit):
        infer_field_type("m_name", _sample([{"m_name": d}]), tracker)


def test_infer_integer_and_bool_and_string(tracker):
    assert infer_field_type("m_id", _sample([{"m_id": 42}]), tracker) == "integer"
    assert infer_field_type("m_flag", _sample([{"m_flag": True}]), tracker) == "text"  # bool → text
    assert infer_field_type("m_guid", _sample([{"m_guid": "abc"}]), tracker) == "text"


def test_infer_skips_none_and_all_null_returns_none(tracker):
    assert infer_field_type("m_name",
                            [(0, {"m_name": None}), (1, {"m_name": {loc: "x" for loc in LOCALES}})],
                            tracker) == "locale_text"
    assert infer_field_type("m_name", _sample([{"m_name": None}, {"m_name": None}]), tracker) is None


def test_infer_unknown_type_fatal(tracker):
    with pytest.raises(SystemExit):
        infer_field_type("m_list", _sample([{"m_list": [1, 2, 3]}]), tracker)


# --- normalize_pg_type（spec：int 归一、float8 降 text、未知原样） ---


def test_normalize_pg_types():
    assert normalize_pg_type("int4") == "integer"
    assert normalize_pg_type("int8") == "integer"
    assert normalize_pg_type("float8") == "text"
    assert normalize_pg_type("text") == "text"
    assert normalize_pg_type("locale_text") == "locale_text"
    assert normalize_pg_type("custom_type") == "custom_type"


# --- get_dbf_value（大小写不敏感匹配，先插入先得） ---


def test_get_dbf_value_exact_and_case_insensitive():
    assert get_dbf_value({"m_name": "hello"}, "m_name") == "hello"
    assert get_dbf_value({"m_TextInHand": "text"}, "m_textinhand") == "text"
    assert get_dbf_value({"m_name": "x"}, "m_notexist") is None


def test_get_dbf_value_first_inserted_wins():
    assert get_dbf_value({"m_Name": "first", "m_name": "second"}, "m_name") == "first"


# --- resolve_set_id（spec 步骤 7：always 优先、次选第一个 post_*、pre 丢弃） ---


def test_resolve_always_takes_priority(tracker):
    entries = [(5, 100), (10, 200)]
    assert resolve_set_id(1, entries, {5: "always", 10: "post_rotation"}, tracker) == 100


def test_resolve_first_post_wins_and_multiple_posts_warn(tracker):
    entries = [(5, 100), (10, 200)]
    with patch.object(tracker, "warn") as warn_mock:
        sid = resolve_set_id(1, entries, {5: "post_a", 10: "post_b"}, tracker)
    assert sid == 100
    warn_mock.assert_called_once()


def test_resolve_pre_discarded(tracker):
    assert resolve_set_id(1, [(5, 100)], {5: "pre_rotation"}, tracker) is None


def test_resolve_unknown_event_type_error(tracker):
    assert resolve_set_id(1, [(5, 100)], {5: "weird_event"}, tracker) is None
    assert tracker.error_count >= 1


def test_resolve_event_not_in_map_skipped(tracker):
    assert resolve_set_id(1, [(99, 999), (5, 100)], {5: "always"}, tracker) == 100


# --- step_parse_set_timing（spec 步骤 7：error 降级全 NULL） ---


def test_parse_set_timing_returns_map(tracker):
    records = [
        {"m_cardId": 1, "m_eventTimingEvent": 5, "m_cardSetId": 100},
        {"m_cardId": 2, "m_eventTimingEvent": 10, "m_cardSetId": 200},
    ]
    with patch.object(dbf, "read_records", return_value=records):
        assert step_parse_set_timing({5: "always", 10: "always"}, tracker) == {1: 100, 2: 200}


def test_parse_set_timing_error_degrades_to_empty(tracker):
    with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
        assert step_parse_set_timing({}, tracker) == {}
    assert tracker.error_count == 1


# --- _create_table（spec 步骤 6：分区父表 + 列序） ---


def test_create_table_ddl(tracker):
    cur = MagicMock()
    _create_table(_conn(cur), {"m_id": "integer", "m_name": "locale_text", "m_cost": "integer"}, tracker)
    ddl = cur.execute.call_args[0][0]
    assert "CREATE TABLE card_asset_data" in ddl
    assert "version_id INTEGER NOT NULL" in ddl
    assert "PRIMARY KEY (version_id, m_id)" in ddl
    assert "PARTITION BY LIST (version_id)" in ddl
    assert ddl.index("m_id") < ddl.index("m_name") < ddl.index("m_cost")  # 插入序即列序


# --- _migrate_table（spec：加列 ALTER、类型变 fatal、消失列不动） ---


def test_migrate_adds_new_column(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [("m_id", "int4"), ("m_name", "locale_text")]
    _migrate_table(_conn(cur), {"m_id": "integer", "m_name": "locale_text", "m_newcol": "text"}, tracker)
    alters = [c for c in cur.execute.call_args_list if "ALTER TABLE" in c[0][0]]
    assert len(alters) == 1
    assert "ADD COLUMN m_newcol text" in alters[0][0][0]


def test_migrate_type_change_fatal(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [("m_id", "int4"), ("m_name", "text")]
    with pytest.raises(SystemExit):
        _migrate_table(_conn(cur), {"m_id": "integer", "m_name": "locale_text"}, tracker)


def test_migrate_removed_column_no_alter(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [("m_id", "int4"), ("m_oldcol", "text")]
    _migrate_table(_conn(cur), {"m_id": "integer"}, tracker)
    assert not [c for c in cur.execute.call_args_list if "ALTER TABLE" in c[0][0]]


def test_migrate_identical_no_ddl(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [("m_id", "int4"), ("m_name", "locale_text")]
    _migrate_table(_conn(cur), {"m_id": "integer", "m_name": "locale_text"}, tracker)
    assert not [c for c in cur.execute.call_args_list if "ALTER TABLE" in c[0][0]]


# --- _ensure_indexes（trgm 双索引） ---


def test_ensure_indexes_creates_both(tracker):
    cur = MagicMock()
    _ensure_indexes(_conn(cur), tracker)
    calls = [c[0][0] for c in cur.execute.call_args_list]
    assert any("idx_card_asset_data_name_zhcn_trgm" in c for c in calls)
    assert any("idx_card_asset_data_name_enus_trgm" in c for c in calls)


def test_ensure_indexes_fatal_on_pg_error(tracker):
    import psycopg2
    cur = MagicMock()
    cur.execute.side_effect = psycopg2.Error("boom")
    with pytest.raises(SystemExit):
        _ensure_indexes(_conn(cur), tracker)


# --- _clean_card（spec：locale 展开 14 位、event 转名、标量透传） ---


def test_clean_card_locale_expansion(tracker):
    loc_values = list("abcdefghijklmn")
    result = _clean_card({"m_name": {"m_locValues": loc_values, "m_locId": 1}}, {}, tracker)
    assert result["m_name"]["enUS"] == "a"
    assert result["m_name"]["zhCN"] == "m"


def test_clean_card_locale_wrong_length_fatal(tracker):
    with pytest.raises(SystemExit):
        _clean_card({"m_name": {"m_locValues": ["a", "b"], "m_locId": 1}}, {}, tracker)


def test_clean_card_event_conversion(tracker):
    assert _clean_card({"m_craftingEvent": 5}, {5: "always"}, tracker)["m_craftingEvent"] == "always"
    assert _clean_card({"m_craftingEvent": 999}, {}, tracker)["m_craftingEvent"].startswith("!UNKNOWN:")
    assert _clean_card({"m_craftingEvent": "already_string"}, {}, tracker)["m_craftingEvent"] == "already_string"


def test_clean_card_scalars_passthrough(tracker):
    rec = {"m_quest": True, "m_ID": 42, "m_noteMiniGuid": "HERO_01"}
    result = _clean_card(rec, {}, tracker)
    assert result["m_quest"] is True
    assert result["m_ID"] == 42
    assert result["m_noteMiniGuid"] == "HERO_01"


# --- step_get_version（spec：version 空 → fatal） ---


def test_get_version_returns_id(tracker):
    cur = MagicMock()
    cur.fetchone.return_value = (7,)
    assert step_get_version(_conn(cur), tracker) == 7


def test_get_version_fatal_when_empty(tracker):
    cur = MagicMock()
    cur.fetchone.return_value = None
    with pytest.raises(SystemExit):
        step_get_version(_conn(cur), tracker)


# --- step_check_complete（spec 步骤 10：幂等 + card_set 空自愈重导） ---


def test_check_complete_skips_when_both_tables_have_rows(tracker):
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [
        (True,), (5,), (True,), (3,)]
    with pytest.raises(SystemExit):
        step_check_complete(conn, 7, tracker)
    conn.close.assert_called_once()


def test_check_complete_set_empty_reimports_instead_of_skip(tracker):
    """cad 有行而 card_set 空 → warn + 落入重导（幂等自愈层，decision 2026-08-23 承重）。"""
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [
        (True,), (5,), (True,), (0,)]
    step_check_complete(conn, 7, tracker)  # 不退出——重导路径
    conn.close.assert_not_called()


def test_check_complete_table_missing_returns(tracker):
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [(False,)]
    step_check_complete(conn, 7, tracker)
    conn.close.assert_not_called()


def test_check_complete_zero_rows_proceeds(tracker):
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [(True,), (0,)]
    step_check_complete(conn, 7, tracker)
    conn.close.assert_not_called()


# --- step_write（spec 步骤 8/9：两表两事务 + 提交后计数对账） ---


def test_write_two_transactions_with_post_commit_reconciliation(tracker):
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [(1,), (1,)]
    cards = [(7, {"m_ID": 7})]

    with patch("src.pipeline.card_asset_data.main.execute_values") as mock_ev, \
         patch("src.pipeline.card_asset_data.main._col_type", return_value="text"):
        step_write(conn, 7, cards, {7: 5}, None, tracker)

    assert conn.commit.call_count == 2  # cad 一事务、card_set 一事务
    insert_sqls = [c.args[1] for c in mock_ev.call_args_list]
    assert any("INSERT INTO card_asset_data" in s for s in insert_sqls)
    assert any("INSERT INTO card_set" in s for s in insert_sqls)
    assert tracker.error_count == 0  # 对账通过：实存 1/1 == 构造 1/1


def test_write_reconciliation_mismatch_records_error(tracker):
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [(5,), (1,)]  # 对不上

    with patch("src.pipeline.card_asset_data.main.execute_values"), \
         patch("src.pipeline.card_asset_data.main._col_type", return_value="text"):
        step_write(conn, 7, [(7, {"m_ID": 7})], {}, None, tracker)

    assert tracker.error_count == 1  # error 不炸管线——退出码 2 由尾部 summary 暴露


def test_write_cad_error_rolls_back_first_transaction(tracker):
    """第一事务失败对称分支：card_asset_data INSERT 抛错 → 未提交、第二事务未开始。"""
    conn = _conn()

    with patch("src.pipeline.card_asset_data.main.execute_values", side_effect=Exception("db error")),          patch("src.pipeline.card_asset_data.main._col_type", return_value="text"):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, 7, [(7, {"m_ID": 7})], {7: 5}, None, tracker)

    assert conn.commit.call_count == 0
    conn.rollback.assert_called_once()


def test_write_card_set_error_rolls_back_second_transaction_only(tracker):
    conn = _conn()
    cards = [(7, {"m_ID": 7})]

    ev_calls = {"n": 0}

    def fake_ev(cur, sql, values, **kw):
        ev_calls["n"] += 1
        if "card_set" in sql:
            raise Exception("db error")

    with patch("src.pipeline.card_asset_data.main.execute_values", side_effect=fake_ev), \
         patch("src.pipeline.card_asset_data.main._col_type", return_value="text"):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, 7, cards, {7: 5}, None, tracker)

    assert conn.commit.call_count == 1  # 第一事务已提交
    conn.rollback.assert_called_once()


# --- 入口归一（decision 2026-08-23-cad-intake-normalization） ---


def test_write_normalizes_missing_fields_by_type(tracker):
    """dbf 记录缺字段：text→""、int→0、locale_text→全空；按列计入 error。"""
    conn = _conn()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchall.return_value = [("m_textinhand", 5), ("m_cardtextbuildertype", 6), ("m_noteminiguid", 7)]
    cur.fetchone.side_effect = [(1,), (1,)]  # 提交后计数对账

    col_types = {"m_textinhand": "locale_text", "m_cardtextbuildertype": "int4", "m_noteminiguid": "text"}
    with patch("src.pipeline.card_asset_data.main.execute_values") as mock_ev, \
         patch("src.pipeline.card_asset_data.main._col_type", side_effect=lambda c, col: col_types[col]):
        step_write(conn, 7, [(7, {"m_ID": 7})], {}, None, tracker)  # 记录缺全部三字段

    # 第一段 INSERT（card_asset_data）的行：version_id + 三列按类型归一
    cad_rows = mock_ev.call_args_list[0].args[2]
    assert cad_rows == [(7, ("",) * 14, 0, "")]
    assert tracker.error_count == 3  # 每列一条替换计数（summary 露头不阻断）
