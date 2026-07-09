"""card_text_renderer 入口 —— 根据 card_text_builder_type 分发到对应的 builder。

每个 builder 是一个函数，签名:
    build(card_data: dict, locale: str) -> str

card_data 格式（即 card_raw.data 的 Python dict）:
    {
        "CARD": {
            "m_ID": 67633,
            "m_cardTextBuilderType": 0,
            "m_textInHand": {"zhCN": "<b>嘲讽</b>", ...},
            ...
        },
        "tags": {48: 10, 199: 3, ...},
        "set_id": 18
    }

game_strings 已硬编码至 game_strings_hardcoded.py（2026-06-15），不再依赖游戏安装目录。
"""

from .builders import BUILDERS


def build_text(card_data: dict, locale: str = "zhCN") -> str:
    """入口：传入 card_raw.data，返回渲染后的卡牌描述文本。"""
    builder_type = card_data.get("CARD", {}).get("m_cardTextBuilderType", 0)
    builder = BUILDERS.get(builder_type)
    if builder is None:
        builder = BUILDERS[0]
    return builder(card_data, locale)


