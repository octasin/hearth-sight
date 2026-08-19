# CORPSE (2559)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 127 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 126 cards

## 机制

CORPSE 是死亡骑士（Death Knight）职业的专属资源机制——"尸体"。从名称推断，该 tag 标记卡牌是否消耗/产出尸体资源。卡牌可通过 CORPSE tag 声明消耗多少尸体（类似法力水晶费用），或通过异能产生尸体。

dbf 中 126 张卡牌带有此 tag，值全部为 1 且均为 `isReferenceTag`，说明是布尔型标记（拥有即表示与尸体机制相关），而非数值型消耗量。KEYWORD_TEXT 中注册为 `GLOBAL_KEYWORD_CORPSE`，游戏内有对应的本地化文本。具体尸体计数和消耗逻辑由服务端控制，客户端代码不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1661）
```csharp
CORPSE = 2559,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 126 | 值全为 1，全部 `isReferenceTag: 1`——布尔标记，非数值消耗量 |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_CORPSE` → `GLOBAL_KEYWORD_CORPSE_TEXT`，tooltip 初始化顺序 134000，`m_noteDesc`: "Corpse" |

## 关联 tag

从相邻枚举值推断，CORPSE 可能与死亡骑士的其他资源标记有关联，但客户端代码不可得，无法确认具体关联方式。无明确关联 tag。
