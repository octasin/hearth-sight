# START_WITH_1_HEALTH (372)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，START_WITH_1_HEALTH 可能标记一个随从牌在对局开始时只有 1 点生命值——推测用于冒险模式中的特殊规则（如英雄难度 Boss 的随从有特殊起始属性）。

客户端代码中未找到此 tag 的消费逻辑，CARD_TAG.json 中无记录，dbf 中也无记录。无法确认此 tag 是否在实际游戏中被使用——可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。

GAME_TAG.cs 中相邻枚举值包括 AI_MUST_PLAY (367, 行 1149) 和 CUSTOM_KEYWORD_EFFECT (376, 行 1169)，START_WITH_1_HEALTH 居中（行 1159, 显式赋值 = 372）。这些相邻 tag 与此 tag 无明显语义关联。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1159）
```csharp
START_WITH_1_HEALTH = 372,
```

## 关联 tag

无明确关联 tag。
