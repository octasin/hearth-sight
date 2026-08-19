# DARK_GIFT (3627)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 22 条记录 (CARD_TAG.json 21 + KEYWORD_TEXT.json 1)
> `_query_card_tag.py` → 21 cards

## 机制

DARK_GIFT 是"黑暗之赐"关键词的标记 tag。从名称推断：拥有此 tag 的卡牌与"黑暗之赐"机制相关——附加在随从上的增益效果。

游戏字符串定义：英文 "Dark Gift" / "A bonus attached to a minion."，中文 "黑暗之赐" / "附加在随从上的增益。" 此外还有 `DARK_GIFT_BONUS` 和 `DARK_GIFT_BONUS_MULTI` 相关字符串，用于描述多个黑暗之赐叠加的场景（"This minion has {0} Dark Gifts" / "本随从拥有{0}项黑暗之赐"）。

CARD_TAG 中 21 条记录，全部值为 1、全部带有 isReferenceTag=1。tag 值通过 dbf 引用系统间接关联到卡牌。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用——写入和消费逻辑均在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2177）
```csharp
DARK_GIFT,
```

注：DARK_GIFT 未显式赋值，在枚举中紧跟 IMBUE = 3626，按 C# 自动递增规则值为 3627。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 21 | 所有值=1, 全部 isReferenceTag=1——通过 tag 引用间接关联 |
| KEYWORD_TEXT | 1 | m_ID=319, 关键词文本键名 `GLOBAL_KEYWORD_DARKGIFT`, 英文 "Dark Gift"，中文 "黑暗之赐" |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAS_DARK_GIFT | 3880 | 拥有黑暗之赐标记——推测用于标记已获得黑暗之赐增益的随从 |
