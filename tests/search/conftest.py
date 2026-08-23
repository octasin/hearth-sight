"""search 测试共用设施——受控 registry 套件。

parser/sql_builder 的字段名与标签值查询走四个 TomlStore registry 单例 +
tag_enum 单例，真单例背后是三写者活数据（管线再生成 + Web 编辑 + 人工标注
均可改名）——测试期望值不得随活数据漂移（病理⑥；W3 ⑪ 的 hop_names fixture
是单点先例，本套件为推广：真类新实例 + 受控 TOML/PG 数据，patch 到
parser / field_resolver / tokenizer / sql_builder（含 _special 子模块与排序
延迟 import）的引用点，进程内不影响生产单例）。
hop_names 的 380/1086 card_id 钉名已并入本套件。
"""

from unittest.mock import MagicMock, patch

import pytest
import tomli_w

from src.infra.locale_text import LOCALES
from src.server.infra.tag_enum import TagEnum

# tag_registry：覆盖 parser 测试所需字段形态（scalar/enum/bool/card_id）
_TAG_TOML = {
    "48": {"name": "费用", "game_tag_name": "COST", "type": "scalar"},
    "45": {"name": "生命值", "game_tag_name": "HEALTH", "type": "scalar"},
    "203": {"name": "稀有度", "game_tag_name": "RARITY", "type": "enum",
            "enum_ref": "s_rarityNames"},
    "190": {"name": "嘲讽", "game_tag_name": "TAUNT", "type": "bool"},
    "1635": {"name": "法术派系", "type": "enum", "enum_ref": "s_schoolNames"},
    "380": {"name": "英雄技能牌", "type": "card_id"},
    "1086": {"name": "升级技能牌", "type": "card_id"},
}

# card_asset_registry：裸列（m_ID）+ locale 列（m_name/m_howtoget）
_ASSET_TOML = {
    "m_ID": {"name": "编号", "type": "number", "aliases": ["m_id"]},
    "m_name": {"name": "名称", "type": "locale_string", "aliases": []},
    "m_howtoget": {"name": "获取方式", "type": "locale_string", "aliases": []},
}

# special_fields：parser 测试用到的全部 field_key
_SPECIAL_TOML = {
    "classes": {"label": "职业", "type": "enum_set", "aliases": []},
    "race": {"label": "种族", "type": "enum_set", "aliases": []},
    "keywords": {"label": "关键字", "type": "enum_set", "aliases": []},
    "ref_keywords": {"label": "引用关键字", "type": "enum_set", "aliases": []},
    "set": {"label": "扩展包", "type": "enum_set", "aliases": []},
    "standard": {"label": "标准模式", "type": "bool", "aliases": []},
    "wild": {"label": "狂野模式", "type": "bool", "aliases": []},
    "plain_text": {"label": "描述", "type": "string", "aliases": []},
}

# composites：label 匹配用（sources 形态与真文件同构）
_COMPOSITE_TOML = [
    {"label": "酒馆·种族绑定", "type": "enum_set", "enum_ref": "s_raceNames",
     "sources": [{"tag_id": 2703, "mode": "enum"}]},
]


def _te_row(variant, value, zh):
    return (variant, value, *[zh if loc == "zhCN" else None for loc in LOCALES])


def _make_tag_enum():
    """真 TagEnum + mock PG——parser 验证用 variant/label 全集。"""
    rows = [
        _te_row("s_rarityNames", 5, "传说"),
        _te_row("s_schoolNames", 1, "火焰"),
        _te_row("s_schoolNames", 2, "冰霜"),
        _te_row("s_classNames", 4, "法师"),
        _te_row("s_classNames", 6, "牧师"),
        _te_row("s_classNames", 7, "战士"),
        _te_row("s_raceNames", 20, "鱼人"),
        _te_row("s_raceNames", 21, "野兽"),
        _te_row("s_raceNames", 18, "元素"),
    ]
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchall.return_value = rows
    conn.cursor.return_value = cur
    te = TagEnum()
    with patch("src.server.infra.tag_enum.connect", return_value=conn):
        te.load()
    return te


def _stub_set_registry():
    """set_registry 受控替身——_special 的 set 翻译只消费 all()/find_by_name。"""
    from types import SimpleNamespace
    sr = SimpleNamespace()
    sr.all = lambda: []
    sr.find_by_name = lambda name, locale=None: None
    return sr


def _write_toml(tmp_path, name, data):
    p = tmp_path / name
    with open(p, "wb") as f:
        tomli_w.dump(data, f)
    return p


def _make_registries(tmp_path):
    from src.server.infra.card_asset_registry import CardAssetRegistry
    from src.server.infra.composite_registry import CompositeRegistry
    from src.server.infra.special_field_registry import SpecialFieldRegistry
    from src.server.infra.tag_registry import TagRegistry

    tr = TagRegistry()
    tr._path = _write_toml(tmp_path, "tag_registry.toml",
                           {"metadata": {"version": "test"}, "tags": _TAG_TOML})
    car = CardAssetRegistry()
    car._path = _write_toml(tmp_path, "card_asset_registry.toml",
                            {"metadata": {"version": "test"}, "fields": _ASSET_TOML})
    sfr = SpecialFieldRegistry()
    sfr._path = _write_toml(tmp_path, "special_fields.toml",
                            {"fields": _SPECIAL_TOML})
    cr = CompositeRegistry()
    cr._path = _write_toml(tmp_path, "composites.toml", {"fields": _COMPOSITE_TOML})
    return tr, car, sfr, cr


@pytest.fixture(autouse=True)
def pinned_registries(tmp_path):
    tr, car, sfr, cr = _make_registries(tmp_path)
    te = _make_tag_enum()
    envs = [
        patch("src.server.search.parser._tr", tr),
        patch("src.server.search.parser._te", te),
        patch("src.server.search.field_resolver._tr", tr),
        patch("src.server.search.field_resolver._car", car),
        patch("src.server.search.field_resolver._cr", cr),
        patch("src.server.search.field_resolver._sfr", sfr),
        patch("src.server.search.tokenizer._tr", tr),
        patch("src.server.search.sql_builder._tr", tr),
        patch("src.server.search.sql_builder._te", te),
        # _special.py 自有活单例导入（classes/race/set/composite SQL 用）；
        # set_registry 为 server 缓存单例，白盒预置受控行防 PG 触达
        patch("src.server.search.sql_builder._special._tr", tr),
        patch("src.server.search.sql_builder._special._te", te),
        patch("src.server.search.sql_builder._special._cr", cr),
        patch("src.server.search.sql_builder._special._sr", _stub_set_registry()),
        # __init__ 排序路径的函数内延迟 import
        patch("src.server.infra.composite_registry.composite_registry", cr),
    ]
    for e in envs:
        e.start()
    yield
    for e in envs:
        e.stop()
