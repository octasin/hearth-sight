"""TagEnum 双向字典缓存与 bitfield 解析。

意图源: src/server/infra/tag_enum.py 模块 docstring（无专属 spec；消费者契约见
docs/specs/web/card_details/spec.md §tags 富化）。数据经 mock PG connect 注入
（fetchall 行按 LOCALES 列序），_load 构建、全部查询与 parse_bitfield 走真实现；
legacy 直接注入 _forward 私有字段的手法弃——_load 的行→索引构建零覆盖。
"""

from unittest.mock import MagicMock, patch

from src.infra.locale_text import LOCALES
from src.server.infra.tag_enum import TagEnum


# ── 数据构造 ───────────────────────────────────────────────────────────────────


def _pg(rows: list[tuple]):
    """mock connect：fetchall 返回 rows（(variant, value, *locale_texts)）。"""
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchall.return_value = rows
    conn.cursor.return_value = cur
    return patch("src.server.infra.tag_enum.connect", return_value=conn), conn


def _load(rows: list[tuple]) -> TagEnum:
    ctx, _ = _pg(rows)
    with ctx:
        te = TagEnum()
        te.load()
    return te


def _row(variant: str, value: int, **locales) -> tuple:
    """(variant, value, *locale_texts)，未给定的 locale 为 None（SQL NULL）。"""
    return (variant, value, *[locales.get(loc) for loc in LOCALES])


def _class_rows():
    return [
        _row("s_classNames", 0, zhCN="无效", enUS="INVALID"),
        _row("s_classNames", 4, zhCN="法师", enUS="Mage"),
        _row("s_classNames", 8, zhCN="猎人", enUS="Hunter"),
    ]


def _set_rows():
    """docstring 判例数据："经典" → (3, 1646) 多 value 同 label。

    1646 行故意排在 3 之前注入——SQL ORDER BY 的升序由 _load 的 sorted()
    保证，倒序注入让该排序成为承重差异（去掉 sorted() 测试即红）。
    """
    return [
        _row("s_cardSetNames", 1646, zhCN="经典", enUS="Classic"),
        _row("s_cardSetNames", 1517, zhCN="外域的灰烬", enUS="Ashes of Outland"),
        _row("s_cardSetNames", 3, zhCN="经典", enUS="Classic"),
    ]


# ── _load 构建 ─────────────────────────────────────────────────────────────────


class TestLoad:
    def test_builds_bidirectional_index(self):
        te = _load(_class_rows())
        assert te.get_label("s_classNames", 4) == "法师"
        assert te.get_value("s_classNames", "法师") == (4,)

    def test_multi_value_same_label_sorted_tuple(self):
        """docstring 判例：多 value 映射同一 label → 升序 tuple。"""
        te = _load(_set_rows())
        assert te.get_value("s_cardSetNames", "经典") == (3, 1646)

    def test_empty_zhcn_label_not_in_reverse(self):
        """zhCN 为空/NULL 的行不进反向索引，正向仍可查。"""
        te = _load([
            _row("s_test", 1, zhCN="有", enUS="yes"),
            _row("s_test", 2, zhCN="", enUS="empty"),
            _row("s_test", 3, enUS="null"),
        ])
        assert te.get_value("s_test", "") == ()
        assert te.get_value("s_test", "null") == ()
        assert te.get_label("s_test", 2) == ""
        assert te.get_label("s_test", 3) == ""

    def test_null_locale_downgraded_to_empty_string(self):
        """SQL NULL locale → ""（row[i] or "" 归一）。"""
        te = _load([_row("s_test", 1, zhCN="中")])
        labels = te.get_labels("s_test", 1)
        assert labels["zhCN"] == "中"
        assert labels["enUS"] == ""
        assert labels["jaJP"] == ""

    def test_lazy_load_connects_once(self):
        ctx, conn = _pg(_class_rows())
        with ctx:
            te = TagEnum()
            assert conn.cursor.call_count == 0  # 构造不连 PG
            te.get_label("s_classNames", 4)     # 首次访问触发加载
            assert conn.cursor.call_count == 1
            te.get_value("s_classNames", "猎人")
            te.labels("s_classNames")
            assert conn.cursor.call_count == 1  # 之后零查询


# ── 查询 ───────────────────────────────────────────────────────────────────────


class TestGetLabel:
    def test_default_zhcn_and_explicit_locale(self):
        te = _load(_class_rows())
        assert te.get_label("s_classNames", 4) == "法师"
        assert te.get_label("s_classNames", 4, "enUS") == "Mage"

    def test_missing_returns_none(self):
        te = _load(_class_rows())
        assert te.get_label("s_classNames", 99) is None
        assert te.get_label("s_nonexistent", 4) is None


class TestGetLabels:
    def test_full_locale_dict(self):
        te = _load(_class_rows())
        labels = te.get_labels("s_classNames", 4)
        assert labels["zhCN"] == "法师"
        assert labels["enUS"] == "Mage"

    def test_returns_copy(self):
        te = _load(_class_rows())
        labels = te.get_labels("s_classNames", 4)
        labels["zhCN"] = "corrupted"
        assert te.get_labels("s_classNames", 4)["zhCN"] == "法师"

    def test_missing_returns_none(self):
        te = _load(_class_rows())
        assert te.get_labels("s_classNames", 99) is None


class TestGetValue:
    def test_hit_and_miss(self):
        te = _load(_class_rows())
        assert te.get_value("s_classNames", "猎人") == (8,)
        assert te.get_value("s_classNames", "术士") == ()
        assert te.get_value("s_nonexistent", "法师") == ()


class TestLabelsValues:
    def test_labels_full_dict_and_copy(self):
        te = _load(_class_rows())
        labels = te.labels("s_classNames")
        assert set(labels) == {0, 4, 8}
        labels[4]["zhCN"] = "corrupted"
        assert te.labels("s_classNames")[4]["zhCN"] == "法师"

    def test_labels_missing_variant_empty(self):
        te = _load(_class_rows())
        assert te.labels("s_nonexistent") == {}

    def test_values_dict(self):
        te = _load(_set_rows())
        assert te.values("s_cardSetNames")["经典"] == (3, 1646)
        assert te.values("s_nonexistent") == {}


class TestMeta:
    def test_variants_sorted(self):
        te = _load(_class_rows() + _set_rows())
        assert te.variants == ["s_cardSetNames", "s_classNames"]

    def test_contains(self):
        te = _load(_class_rows())
        assert "s_classNames" in te
        assert "s_nonexistent" not in te

    def test_len_sums_across_variants(self):
        te = _load(_class_rows() + _set_rows())
        assert len(te) == 6


class TestReload:
    def test_reload_replaces_data(self):
        te = _load(_class_rows())
        with _pg([_row("s_other", 1, zhCN="新")])[0]:
            te.reload()
        assert te.get_label("s_classNames", 4) is None  # 旧数据清空
        assert te.get_label("s_other", 1) == "新"
        assert te.variants == ["s_other"]


# ── parse_bitfield ─────────────────────────────────────────────────────────────


def _bitfield_rows():
    """enum 1/2/3 → bit 1/2/4；enum 0 存在（迭代时跳过）。"""
    return [
        _row("s_testNames", 0, zhCN="无效"),
        _row("s_testNames", 1, zhCN="火焰"),
        _row("s_testNames", 2, zhCN="冰霜"),
        _row("s_testNames", 3, zhCN="奥术"),
    ]


class TestParseBitfield:
    def setup_method(self):
        self.te = _load(_bitfield_rows())

    def test_single_bits(self):
        assert self.te.parse_bitfield("s_testNames", 1) == [{"label": "火焰", "bit": 1}]
        assert self.te.parse_bitfield("s_testNames", 2) == [{"label": "冰霜", "bit": 2}]
        assert self.te.parse_bitfield("s_testNames", 4) == [{"label": "奥术", "bit": 4}]

    def test_multiple_bits(self):
        assert self.te.parse_bitfield("s_testNames", 3) == [
            {"label": "火焰", "bit": 1},
            {"label": "冰霜", "bit": 2},
        ]
        assert self.te.parse_bitfield("s_testNames", 5) == [  # bits 0+2，跳过冰霜
            {"label": "火焰", "bit": 1},
            {"label": "奥术", "bit": 4},
        ]
        assert self.te.parse_bitfield("s_testNames", 7) == [
            {"label": "火焰", "bit": 1},
            {"label": "冰霜", "bit": 2},
            {"label": "奥术", "bit": 4},
        ]

    def test_zero_value_returns_none(self):
        assert self.te.parse_bitfield("s_testNames", 0) is None

    def test_unknown_variant_returns_none(self):
        assert self.te.parse_bitfield("s_nonexistent", 7) is None

    def test_enum_val_zero_skipped(self):
        """enum_val ≤ 0 不迭代——bit 分解从 enum_val=1（bit 1）起。"""
        assert self.te.parse_bitfield("s_testNames", 1) == [{"label": "火焰", "bit": 1}]

    def test_residual_bits_label_none(self):
        """未知 bit 以 label=None 追加（enum 无 value 4 → bit 8 无名）。"""
        assert self.te.parse_bitfield("s_testNames", 9) == [  # 1 + 8
            {"label": "火焰", "bit": 1},
            {"label": None, "bit": 8},
        ]
        assert self.te.parse_bitfield("s_testNames", 8) == [{"label": None, "bit": 8}]

    def test_negative_value_residual(self):
        """负值补码全 bit 置位：已知 1/2/4 全命中，残余 = -1 & ~7 = -8。"""
        assert self.te.parse_bitfield("s_testNames", -1) == [
            {"label": "火焰", "bit": 1},
            {"label": "冰霜", "bit": 2},
            {"label": "奥术", "bit": 4},
            {"label": None, "bit": -8},
        ]
