# FORGED (3011)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 21 records (CARD_TAG 20 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 20 cards
> 🔵 客户端可验证

## 机制

FORGED 标记一张卡牌是否已经被"锻造"（Forged）。拥有 FORGE 关键词的卡牌可以通过支付费用来"锻造"——从游戏机制推断（非客户端代码直接证明），锻造后的卡牌获得强化效果（如属性提升、效果增强）。FORGED tag 在锻造完成后被设置为 1，表示该卡牌已是锻造状态。

在客户端的消费点是 `HistoryManager` 的历史记录渲染：当一张卡牌被锻造后（拥有 FORGED tag），历史记录 tile 上会展示一个视觉效果标记（`flag = true`），用于区分锻造前后的卡牌状态。该标记与 `IS_USING_PREPARE_OPTION` 并列检查——两者都会触发视觉效果。后续 `JUST_PLAYED` 检查影响同一 tile 的显示逻辑。

该 tag 也在 KEYWORD_TEXT 表中有一条记录（`GLOBAL_KEYWORD_FORGED`），说明"Forged"是一个全局关键词文本，在对局 UI 中可能需要显示。

20 张卡牌在 dbf 中拥有此 tag，值均为 1。推测 dbf 中的预设值 1 是为这些卡牌预留的 tag 槽位——实际对局中服务端 power 脚本在锻造操作完成时将对应实体上的 tag 设为 1。另一种可能是这些卡牌默认即为已锻造状态，但根据 FORGE 关键词的机制设计（需主动支付费用锻造），前一种解释更合理。

### 值的来源

推测由服务端 power 脚本在卡牌被锻造时写入实体。dbf 中 20 张卡牌预设值为 1 只是预留了 tag 槽——实际对局中的值由 power 脚本管理。写入方未在客户端代码中。

### 生命周期

锻造操作发生时由服务端设置。在历史记录渲染时被检查。对局中值可能在 0（未锻造）和 1（已锻造）之间切换——如果卡牌被重新召唤或复制，新实体可能不带 FORGED tag。

## 代码引用

### HistoryManager.cs — 历史记录视觉效果（行：1055-1064）

```csharp
global::Entity originalEntity = sourceInfo.GetOriginalEntity();
bool flag = false;
if (originalEntity != null && originalEntity.IsControlledByFriendlySidePlayer() && originalEntity.HasTag(GAME_TAG.FORGED))
{
	flag = true;
}
if (originalEntity != null && originalEntity.IsControlledByFriendlySidePlayer() && originalEntity.HasTag(GAME_TAG.IS_USING_PREPARE_OPTION))
{
	flag = true;
}
if (originalEntity != null && !originalEntity.HasTag(GAME_TAG.JUST_PLAYED))
```

消费代码：两个并列的 HasTag 检查——FORGED 和 IS_USING_PREPARE_OPTION。当友好方玩家的实体拥有其中一个 tag 时，`flag = true`，触发历史记录 tile 的视觉效果。后续 `JUST_PLAYED` 检查影响同一 tile 的显示逻辑。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGE | 2785 | 锻造关键词——FORGED 是锻造完成后的状态标记，FORGE 是锻造能力的标记 |
| IS_USING_FORGE_OPTION | 2869 | 同锻造系统——IS_USING_FORGE_OPTION 标记锻造操作进行中，FORGED 标记锻造已完成 |
| IS_USING_PREPARE_OPTION | 4450 | 同 HistoryManager 代码块——与 FORGED 并列触发历史记录视觉效果 |

## 值语义

**类型**：布尔

| 值 | 含义 | 卡牌数 |
|----|------|--------|
| 1 | 卡牌已被锻造（获取强化效果） | 20 张卡牌在 dbf 中有此 tag 槽 |
| 0 / 无此 tag | 卡牌尚未被锻造 | 其余所有卡牌 |

## dbf

21 条记录：
- CARD_TAG：20 条（20 张卡牌，值均为 1）
- KEYWORD_TEXT：1 条（`GLOBAL_KEYWORD_FORGED`，`m_text` = `GLOBAL_KEYWORD_FORGED_TEXT`）

KEYWORD_TEXT 的存在说明"Forged"是对局中可见的关键词文本。
