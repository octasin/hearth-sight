# INFUSE (2456)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 64 条记录 (CARD_TAG 56 + KEYWORD_TEXT 1 + SUBSET_RULE 7) | `_query_card_tag.py` → 56 cards

## 机制

INFUSE 是炉石传说中"注能"关键词的 tag。具有注能的卡牌在手牌中时，会在己方友方随从死亡一定数量后"升级"为更强的版本（INFUSED 形态）。

从 dbf 数据推断：此 tag 为二元标记（值恒为 1），标记某卡牌本身即为"可注能"的卡牌形态——即注能前的原始版本。卡牌同时具有 INFUSE (2456) 和 INFUSED (2457) 两张对应卡牌，前者为注能前形态、后者为注能后形态。注能的触发条件（需要多少随从死亡）和转换逻辑由服务端控制，客户端代码不可得。

KEYWORD_TEXT 中此 tag 对应关键词名 `GLOBAL_KEYWORD_INFUSE`（文本键 `GLOBAL_KEYWORD_INFUSE_TEXT`），在游戏中显示为"注能"关键词。

SUBSET_RULE 中 7 条记录关联到不同 subset（1453、1460、17420-17422、17427-17428），用于卡牌子集归类——将具有注能能力的卡牌归入特定分组。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1657）
```csharp
// Token: 0x04010CB2 RID: 68786
INFUSE = 2456,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 56 | 56 张卡牌标记为 INFUSE，值均为 1。其中 2 条 `isReferenceTag=1`，其余为 0。均为注能前原始形态卡牌 |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_INFUSE` / `GLOBAL_KEYWORD_INFUSE_TEXT`——游戏内"注能"关键词文本 |
| SUBSET_RULE | 7 | 关联 subset 1453、1460、17420-17422、17427-17428，用于将注能相关卡牌归入卡牌子集 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| INFUSED | 2457 | 注能的对称面——标记注能后的升级形态卡牌。INFUSE 和 INFUSED 分别对应同一卡牌注能前后的两张卡牌 |
