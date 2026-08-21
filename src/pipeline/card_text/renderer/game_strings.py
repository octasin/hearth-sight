"""GAMEPLAY.txt 字符串查找 —— 替代硬编码的 GS dict。

大部分键从 GAMEPLAY.txt 动态加载。GAMEPLAY_UNKNOWN_CREATED_BY 硬编码：
防止游戏更新时删除该条目，导致所有占位符渲染崩掉。
"""

from src.infra.strings import strings

# 某张牌/another card — 渲染兜底占位符（裸值），不能被游戏删除
# 裸真值（游戏表实测无「」，zhCN=某张牌 enUS=another card；「」由 builders._fill_unknown
# 统一恰好加一层——模板自带括号时不重复，用户裁决 2026-08-22）
_UNKNOWN_CREATED_BY = {
    "zhCN": "某张牌", "enUS": "another card", "koKR": "다른 카드",
    "jaJP": "別のカード", "deDE": "eine andere Karte", "frFR": "une autre carte",
    "esES": "otra carta", "esMX": "otra carta", "itIT": "un'altra carta",
    "ptBR": "outro card", "ruRU": "другая карта", "thTH": "การ์ดอื่น",
    "plPL": "inna karta", "zhTW": "其他卡牌",
}

_HARDCODED = {"GAMEPLAY_UNKNOWN_CREATED_BY": _UNKNOWN_CREATED_BY}


def get_gs(locale: str, key: str, default: str = "") -> str:
    if key in _HARDCODED:
        return _HARDCODED[key].get(locale, _HARDCODED[key].get("enUS", default))

    data = strings.load(locale, "GAMEPLAY")
    if strings.is_error(data):
        data = strings.load("enUS", "GAMEPLAY")
        if strings.is_error(data):
            return default
    return data.get(key, default)
