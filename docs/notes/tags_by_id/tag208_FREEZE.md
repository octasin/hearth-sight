# FREEZE (208)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 277 records (CARD_TAG 276 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 276 cards

## 机制

FREEZE 是一个关键词 tag，表示卡牌具有"冻结"效果——冻结一个敌方角色，使其失去下一次攻击机会。它与 `FROZEN`（260）不同：FREEZE 是卡牌上的关键词（表示"此卡牌具有冻结效果"），FROZEN 是目标实体上的状态（表示"此角色被冻结了"）。

客户端唯一的消费代码在 TutorialKeywordManager 中——教程模式检查卡牌是否具有 FREEZE 关键词，有则设置冻结关键词提示面板。

客户端的 enum_only 引用意味着 FREEZE 的实际作用逻辑由服务端处理（在打出时设置目标的 FROZEN 状态）。客户端只需知道卡牌上有这个关键词以便 UI 显示。

### 值的来源

dbf 静态数据：276 张卡牌在 CARD_TAG 中预设有 FREEZE=1。KEYWORD_TEXT 提供本地化文本。

### 生命周期

- **写入**：卡牌创建时从 dbf 静态加载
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
```

FREEZE 在教程关键词列表中位于 FROZEN 之后、WINDFURY 之前——FROZEN 和 FREEZE 被相邻检查，反映了它们之间的因果关系。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FROZEN | 260 | 因果关系——FREEZE 关键词的卡牌打出后设置目标 FROZEN；TutorialKeywordManager 中两者相邻 |
| WINDFURY | 189 | TutorialKeywordManager 列表中 FREEZE 之后的关键词 |
| OVERLOAD | 215 | TutorialKeywordManager 列表中相邻的关键词标签 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 卡牌无冻结关键词 |
| 1 | 卡牌具有冻结关键词——打出时冻结目标 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 276 | 276 张卡牌挂 FREEZE=1 |
| KEYWORD_TEXT | 1 | 关键词本地化文本 |
