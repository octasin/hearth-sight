"""SetRegistry 读侧缓存与 is_wild/is_standard 写路径。

意图源: docs/specs/server/infra/set_registry.md（专属 spec）。数据经 mock PG connect
注入（set_registry 表行 tuple + 真 TagEnum 走 mock PG 加载），_load 四索引构建、
查询、_update_bool、reload 全部走真实现；legacy 白盒注入私有字段与 patch _load
的"测 mock" reload 弃。singleton 测 import 机制，空洞弃。
"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.locale_text import LOCALES
from src.server.infra.set_registry import SetRegistry
from src.server.infra.tag_enum import TagEnum

# _load SELECT 的列序（set_registry 表）
_COLUMNS = (
    "set_id", "is_wild", "is_standard", "enum_name", "release_order",
    "is_collectible", "is_expansion", "craftable_when_wild",
    "set_filter_event", "standard_event",
)


# ── 数据构造 ───────────────────────────────────────────────────────────────────


def _sr_row(set_id, enum_name=None, release_order=None, is_wild=False,
            is_standard=False, is_collectible=True):
    return (
        set_id, is_wild, is_standard, enum_name, release_order,
        is_collectible, False, True, "", "",
    )


def _sr_conn(rows):
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchall.return_value = rows
    cur.description = [(c,) for c in _COLUMNS]
    conn.cursor.return_value = cur
    return conn


def _te_row(value, **locales):
    return ("s_cardSetNames", value, *[locales.get(loc) for loc in LOCALES])


def _make_reg(sr_rows, te_rows):
    """已加载的 SetRegistry + 真实 TagEnum（各自走 mock PG _load）。"""
    te = TagEnum()
    te_conn = MagicMock()
    te_cur = MagicMock()
    te_cur.fetchall.return_value = te_rows
    te_conn.cursor.return_value = te_cur

    reg = SetRegistry()
    sr_conn = _sr_conn(sr_rows)
    with patch("src.server.infra.tag_enum.connect", return_value=te_conn), \
         patch("src.server.infra.set_registry.connect", return_value=sr_conn), \
         patch("src.server.infra.set_registry.tag_enum", te):
        reg.load()
    return reg, sr_conn, te


def _sample():
    """3=EXPERT1/经典（与 1646 同名）、4=HOF/荣誉室、17=无 enum 无名。"""
    sr_rows = [
        _sr_row(3, "EXPERT1", release_order=3),
        _sr_row(4, "HOF", release_order=4, is_wild=True),
        _sr_row(17, None, release_order=9, is_collectible=False),
    ]
    te_rows = [
        _te_row(3, zhCN="经典", enUS="Classic", jaJP="クラシック"),
        _te_row(4, zhCN="荣誉室", enUS="Hall of Fame", jaJP="名誉の殿堂"),
        _te_row(1646, zhCN="经典", enUS="Classic"),
    ]
    return _make_reg(sr_rows, te_rows)


# ── _load 构建 ─────────────────────────────────────────────────────────────────


class TestLoad:
    def test_row_dict_full_columns(self):
        reg, _, _ = _sample()
        d = reg.get(3)
        assert d["enum_name"] == "EXPERT1"
        assert d["is_wild"] is False
        assert d["release_order"] == 3
        assert d["craftable_when_wild"] is True

    def test_null_enum_name_not_indexed(self):
        reg, _, _ = _sample()
        assert reg.get(17) is not None          # 行存在
        assert reg.find_by_enum("None") is None  # 但不进 by_enum

    def test_order_follows_release_order(self):
        reg, _, _ = _sample()
        assert [s["set_id"] for s in reg.all()] == [3, 4, 17]

    def test_by_name_duplicate_label_keeps_smallest_id(self):
        """spec 判例：同一 label 映射多个 set_id（"经典"→[3, 1646]）保留最小。"""
        reg, _, _ = _sample()
        assert reg.find_by_name("经典") == 3

    def test_lazy_load_connects_once(self):
        sr_conn = _sr_conn([_sr_row(3, "EXPERT1", 3)])
        reg = SetRegistry()
        with patch("src.server.infra.set_registry.connect", return_value=sr_conn), \
             patch("src.server.infra.set_registry.tag_enum", MagicMock()):
            assert sr_conn.cursor.call_count == 0
            reg.get(3)
            assert sr_conn.cursor.call_count == 1
            reg.find_by_enum("EXPERT1")
            assert sr_conn.cursor.call_count == 1

    def test_empty_table(self):
        reg, _, _ = _make_reg([], [])
        assert reg.get(1) is None
        assert len(reg) == 0
        assert reg.all() == []
        assert reg.name(1) == {}
        assert reg.find_by_enum("X") is None
        assert reg.find_by_name("X") is None


# ── 读 ─────────────────────────────────────────────────────────────────────────


class TestGet:
    def test_hit_and_miss(self):
        reg, _, _ = _sample()
        assert reg.get(3)["enum_name"] == "EXPERT1"
        assert reg.get(999) is None

    def test_returns_internal_reference(self):
        """spec：get 返回内部 dict 引用（调用方不应修改）——与 all() 的拷贝相对。"""
        reg, _, _ = _sample()
        assert reg.get(3) is reg.get(3)


class TestFindByEnum:
    def test_hit_and_miss(self):
        reg, _, _ = _sample()
        assert reg.find_by_enum("EXPERT1") == 3
        assert reg.find_by_enum("HOF") == 4
        assert reg.find_by_enum("CLASSIC") is None  # spec 判例：enum 名是 EXPERT1


class TestFindByName:
    def test_default_zhcn_enus_scope(self):
        reg, _, _ = _sample()
        assert reg.find_by_name("经典") == 3
        assert reg.find_by_name("Classic") == 3

    def test_case_insensitive(self):
        reg, _, _ = _sample()
        assert reg.find_by_name("classic") == 3
        assert reg.find_by_name("CLASSIC") == 3

    def test_specific_locale(self):
        reg, _, _ = _sample()
        assert reg.find_by_name("クラシック", "jaJP") == 3
        assert reg.find_by_name("名誉の殿堂", "jaJP") == 4

    def test_locale_isolation(self):
        """jaJP 文本不匹配 enUS 查询，反之亦然。"""
        reg, _, _ = _sample()
        assert reg.find_by_name("クラシック", "enUS") is None
        assert reg.find_by_name("Classic", "jaJP") is None

    def test_unknown_locale_and_miss(self):
        reg, _, _ = _sample()
        assert reg.find_by_name("Classic", "xxXX") is None
        assert reg.find_by_name("不存在的系列") is None


class TestName:
    def test_full_dict_and_locale(self):
        reg, _, _ = _sample()
        n = reg.name(3)
        assert n["zhCN"] == "经典"
        assert n["enUS"] == "Classic"
        assert reg.name(3, "jaJP") == "クラシック"
        assert reg.name(3, "xxXX") == ""

    def test_missing_set_and_missing_entry(self):
        reg, _, _ = _sample()
        assert reg.name(999) == {}          # set 不存在
        assert reg.name(17) == {}           # set 存在但 tag_enum 无条目
        assert reg.name(17, "zhCN") == ""

    def test_returns_copy(self):
        reg, _, _ = _sample()
        n = reg.name(3)
        n["zhCN"] = "corrupted"
        assert reg.name(3)["zhCN"] == "经典"


class TestAllAndMeta:
    def test_all_returns_copies(self):
        reg, _, _ = _sample()
        sets = reg.all()
        sets[0]["is_wild"] = True
        assert reg.get(3)["is_wild"] is False

    def test_len_contains(self):
        reg, _, _ = _sample()
        assert len(reg) == 3
        assert 3 in reg
        assert 999 not in reg


# ── 写（mock PG 交互）─────────────────────────────────────────────────────────


class TestUpdateBool:
    def _write_ctx(self, rowcount=1, commit_error=None):
        conn = MagicMock()
        cur = MagicMock()
        cur.rowcount = rowcount
        if commit_error:
            conn.commit.side_effect = commit_error
        conn.cursor.return_value = cur
        return patch("src.server.infra.set_registry.connect", return_value=conn), conn

    def test_set_wild_writes_pg_and_cache(self):
        reg, _, _ = _sample()
        ctx, conn = self._write_ctx()
        with ctx:
            reg.set_wild(3, True)
        conn.cursor.return_value.execute.assert_called_once_with(
            "UPDATE set_registry SET is_wild = %s WHERE set_id = %s", (True, 3),
        )
        conn.commit.assert_called_once()
        conn.close.assert_called_once()
        assert reg.get(3)["is_wild"] is True

    def test_set_standard_updates_cache(self):
        reg, _, _ = _sample()
        reg._by_id[3]["is_standard"] = True  # 预置旧值，验证翻转
        ctx, conn = self._write_ctx()
        with ctx:
            reg.set_standard(3, False)
        assert reg.get(3)["is_standard"] is False

    def test_nonexistent_set_keyerror_with_rollback(self):
        """spec：rowcount == 0 → KeyError + ROLLBACK。"""
        reg, _, _ = _sample()
        ctx, conn = self._write_ctx(rowcount=0)
        with ctx:
            with pytest.raises(KeyError, match="set_id 999 not found"):
                reg.set_wild(999, True)
        conn.rollback.assert_called_once()
        conn.commit.assert_not_called()

    def test_commit_failure_rolls_back_and_keeps_cache(self):
        """spec：PG 提交失败 → 异常传播 + ROLLBACK，缓存不更新。"""
        reg, _, _ = _sample()
        ctx, conn = self._write_ctx(commit_error=RuntimeError("PG down"))
        with ctx:
            with pytest.raises(RuntimeError, match="PG down"):
                reg.set_wild(3, True)
        conn.rollback.assert_called_once()
        assert reg.get(3)["is_wild"] is False


# ── reload ─────────────────────────────────────────────────────────────────────


class TestReload:
    def test_reload_replaces_data_and_refreshes_tag_enum_first(self):
        reg, _, te = _sample()
        assert reg.get(3)["enum_name"] == "EXPERT1"
        assert te.get_label("s_cardSetNames", 3) == "经典"

        v2_sr = _sr_conn([_sr_row(99, "NEWSET", release_order=1, is_wild=True)])
        v2_te = MagicMock()
        v2_te_cur = MagicMock()
        v2_te_cur.fetchall.return_value = [
            _te_row(99, zhCN="新系列", enUS="New Set"),
        ]
        v2_te.cursor.return_value = v2_te_cur

        with patch("src.server.infra.tag_enum.connect", return_value=v2_te), \
             patch("src.server.infra.set_registry.connect", return_value=v2_sr), \
             patch("src.server.infra.set_registry.tag_enum", te):
            reg.reload()

        # set_registry 数据换新，旧键消失
        assert len(reg) == 1
        assert reg.get(3) is None
        assert reg.get(99)["enum_name"] == "NEWSET"
        # 同一 TagEnum 实例也被 reload（先刷新 tag_enum——spec 明文）
        assert te.get_label("s_cardSetNames", 3) is None
        assert te.get_label("s_cardSetNames", 99) == "新系列"
        assert reg.find_by_name("新系列") == 99
