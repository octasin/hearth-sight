# MANATHIRST (2498)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 23 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 22 cards

## 机制

MANATHIRST 是炉石的关键词异能，代表"法力渴求"——当玩家拥有的法力水晶达到一定数量时触发额外效果。从名称和 KEYWORD_TEXT 记录推断，这是一个阈值型关键词，格式为"法力渴求（X）"，其中 X 为触发所需的法力水晶数。

dbf 中 22 张卡牌带有 MANATHIRST 值（范围 4-11），每张卡牌的值即是其法力渴求阈值。客户端代码不可得，触发判定和效果结算均由服务端控制。KEYWORD_TEXT 中注册为 `GLOBAL_KEYWORD_MANATHIRST`，游戏内有对应的本地化文本。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1663）
```csharp
MANATHIRST = 2498,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 22 | 值分布：4(1), 5(2), 6(6), 7(4), 8(6), 10(2), 11(1)；全部为直值，无 isReferenceTag |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_MANATHIRST` → `GLOBAL_KEYWORD_MANATHIRST_TEXT`，tooltip 初始化顺序 138000，`m_noteDesc`: "Manathirst (X)" |

## 关联 tag

从相邻枚举值推断，MANATHIRST 可能与其他法力相关机制有关联，但客户端代码不可得，无法确认具体关联方式。无明确关联 tag。
