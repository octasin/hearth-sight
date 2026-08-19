# REWIND (3934)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 27 records (CARD_TAG, KEYWORD_TEXT) | `_query_card_tag.py` → 26 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记一个实体为"倒带"（Rewind）效果源。在卡牌选择（Discover-like）流程中，当触发选择的源实体拥有此 tag 时，当前的历史记录项会被标记为已完成（`MarkCurrentHistoryEntryAsCompleted`），阻止玩家在倒带后继续重放该段历史。

"倒带"是一个游戏机制：在 Discover 选择之后，游戏状态回退到选择前的状态，丢弃所选卡牌引发的所有副作用。此 tag 标记了哪些实体驱动倒带行为——当这些实体触发选择时，历史管理器不再保留后续历史，因为倒带后该段历史将被废弃。

26 张卡牌在 dbf 中配置了此 tag，23 张同时标记了 `isPowerKeywordTag`（表明这是关键词级别的机制标签）。此外 KEYWORD_TEXT 表中有 1 条记录，定义了"Rewind"关键词的本地化文本。

值的来源：卡牌数据静态配置（CARD_TAG），tagValue 均为 1。

### 生命周期

卡牌实体创建时从 dbf 加载。对局过程中不会改变。当该实体触发 Discover/Choice 选择时，`ChoiceCardMgr` 读取此 tag 决定历史管理行为。

## 代码引用

### ChoiceCardMgr.cs — 选择流程中的 Rewind 检查（行：2732）

```csharp
HistoryManager historyManager = HistoryManager.Get();
if (historyManager == null)
{
	return;
}
if (sourceEntity.HasTag(GAME_TAG.REWIND))
{
	historyManager.MarkCurrentHistoryEntryAsCompleted();
}
```

当触发卡牌选择的源实体拥有 REWIND tag 时，立即将当前历史记录条目标记为已完成。这确保在 Rewind 机制执行回退后，已被标记的历史条目不会被继续重放。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| USED_REWIND | 3945 | 配对使用——Rewind 标记实体可倒带；USED_REWIND 标记已使用过倒带的实体，控制卡牌文本显示 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 1（存在） | 实体是 Rewind 机制源，触发选择时标记历史条目完成 |
| 不存在 | 无 Rewind 行为 |

dbf 记录：26 张卡牌，tagValue 均为 1。23 张含 `isPowerKeywordTag`（关键词标签）。另有 1 条 KEYWORD_TEXT 记录定义本地化文本。
