"""GLOBAL_KEYWORD_BONUSEFFECTS — "额外效果" 多语言泛称。

必须硬编码：游戏原始数据为复数形式（"Bonus Effects"），文本渲染需要单数。
"""

BONUS_EFFECTS: dict[str, str] = {
    "zhCN": "「额外效果」", "enUS": "「Bonus Effect」", "koKR": "「추가 효과」",
    "jaJP": "「ボーナス効果」", "deDE": "「Bonuseffekt」", "frFR": "「Effet bonus」",
    "esES": "「Efecto adicional」", "esMX": "「Efecto adicional」", "itIT": "「Effetto Bonus」",
    "ptBR": "「Efeito Bônus」", "ruRU": "「Дополнительный эффект」", "thTH": "「เอฟเฟกต์โบนัส」",
    "plPL": "「Efekt dodatkowy」", "zhTW": "「加成效果」",
}
