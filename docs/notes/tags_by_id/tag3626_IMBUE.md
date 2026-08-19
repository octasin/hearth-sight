# IMBUE (3626)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 27 条记录 (CARD_TAG.json 26 + KEYWORD_TEXT.json 1)
> `_query_card_tag.py` → 26 cards

## 机制

IMBUE 是"灌注"关键词的标记 tag。从名称推断：拥有此 tag 的卡牌与"灌注"英雄技能机制相关——玩家使用灌注卡牌后获得新的英雄技能，每次灌注都会升级该技能。

游戏字符串定义：英文 "Imbue" / "Get a new Hero Power that upgrades each time you Imbue."，中文 "灌注" / "获得一项新的英雄技能，你每灌注一次，该技能都会升级。"

CARD_TAG 中 26 条记录，全部值为 1、全部带有 isReferenceTag=1。tag 值通过 dbf 引用系统间接关联到卡牌。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用——写入和消费逻辑均在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2175）
```csharp
IMBUE = 3626,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 26 | 所有值=1, 全部 isReferenceTag=1——通过 tag 引用间接关联 |
| KEYWORD_TEXT | 1 | m_ID=318, 关键词文本键名 `GLOBAL_KEYWORD_IMBUE`, 英文 "Imbue"，中文 "灌注" |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMBUE_SUB_COUNTER | 4168 | 灌注子计数器——推测用于跟踪灌注次数（英雄技能升级的计数依据） |
| CARES_ABOUT_IMBUE_CARDS | 3692 | 关注灌注卡牌——推测用于标记与灌注机制互动的卡牌 |
