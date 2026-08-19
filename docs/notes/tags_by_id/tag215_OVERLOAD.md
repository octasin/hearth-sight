# OVERLOAD (215)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 169 records (CARD_TAG 159 + KEYWORD_TEXT 1 + SUBSET_RULE 9) | `_query_card_tag.py` → 159 cards

## 机制

OVERLOAD 是一个关键词 tag，标记卡牌具有"过载"效果——打出此卡牌时，下回合会锁定指定数量的法力水晶。在 dbf 中此 tag 为布尔语义（值=1 表示具有过载），实际的过载锁定数量（1/2/3……）由卡牌 power 脚本决定，不存储在此 tag 中。

这与 `OVERLOAD_OWED`（296，下一回合将锁定的水晶数）和 `OVERLOAD_LOCKED`（393，当前被锁定的水晶数）不同：OVERLOAD 是卡牌上的关键词属性（静态），后两者是 Player 实体上的运行时状态（动态）。

客户端唯一的消费代码在 TutorialKeywordManager 中——检查卡牌是否具有 OVERLOAD 关键词，有则设置过载关键词提示面板。过载的实际法力锁定逻辑完全由服务端处理（在打出卡牌后设置 Player 的 OVERLOAD_OWED，下回合转为 OVERLOAD_LOCKED）。

### 值的来源

dbf 静态数据：159 张卡牌在 CARD_TAG 中预设有 OVERLOAD=1（62 条 isReferenceTag，99 条 isPowerKeywordTag）。KEYWORD_TEXT 提供本地化文本。9 条 SUBSET_RULE 用于卡牌子集筛选。

### 生命周期

- **写入**：卡牌创建时从 dbf 静态加载（值=1 表示具有过载关键词，实际锁定数量由 power 脚本决定）
- **读取**：TutorialKeywordManager 检查并显示关键词面板
- **变化**：对局中保持不变（关键词是卡牌的固有文本属性）
- **持久性**：卡牌生命周期内不变

## 代码引用

### TutorialKeywordManager.cs — 教程关键词面板（行：107-122）

```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.TAUNT);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.STEALTH);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DIVINE_SHIELD);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SPELLPOWER);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.ENRAGED);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.CHARGE);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.BATTLECRY);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.FROZEN);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.FREEZE);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.WINDFURY);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SECRET);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DEATHRATTLE);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.OVERLOAD);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.COMBO);
```

OVERLOAD 在教程关键词列表中位于 DEATHRATTLE 之后、COMBO 之前——属于 14 个核心关键词之一。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERLOAD_OWED | 296 | 下回合将被锁定的法力水晶数（Player 运行时状态）——OVERLOAD 打出后设置此值 |
| OVERLOAD_LOCKED | 393 | 当前回合被锁定的法力水晶数（Player 运行时状态）——上回合的 OVERLOAD_OWED 转为此值 |
| COMBO | 220 | TutorialKeywordManager 列表中 OVERLOAD 之后的相邻关键词 |
| DEATHRATTLE | 217 | TutorialKeywordManager 列表中 OVERLOAD 之前的关键词 |

## 值语义

**类型**：布尔（实际过载数值由 power 脚本决定）

| 值 | 含义 |
|----|------|
| 0 或不设 | 无过载 |
| 1 | 具有过载关键词——实际锁定水晶数由卡牌 power 脚本决定 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 159 | 159 张卡牌挂 OVERLOAD=1（62 条 isReferenceTag，99 条 isPowerKeywordTag） |
| KEYWORD_TEXT | 1 | 关键词本地化文本 |
| SUBSET_RULE | 9 | 卡牌子集筛选规则 |
