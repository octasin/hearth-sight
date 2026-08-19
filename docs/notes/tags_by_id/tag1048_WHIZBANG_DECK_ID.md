# WHIZBANG_DECK_ID (1048)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

WHIZBANG_DECK_ID 是玩家 entity 上的一个 tag，存储 Whizbang 效果分配的套牌 ID。当此 tag 在玩家 entity 上变更时，客户端将其新值存入 `GameMgr.LastGameData.WhizbangDeckID`，用于记录本局被分配到的 Whizbang 套牌。

从名称推断：WHIZBANG 推测为一张卡牌名，DECK_ID 表明此 tag 值是一个套牌模板 ID。推测服务端在对局开始时设置此 tag，将选定的套牌编号传递给客户端。

写入方未在客户端代码中。值推测由服务端在开局时确定。下游读取方（LastGameData.WhizbangDeckID 被何处使用）未在客户端代码中确认。

## 代码引用

### Player.cs — `OnTagChanged()`（行：1296-1304）

```csharp
if (tag != GAME_TAG.WHIZBANG_DECK_ID)
{
	return;
}
if (this.IsLocalUser())
{
	GameMgr.Get().LastGameData.WhizbangDeckID = change.newValue;
	return;
}
```

**消费方式**：OnTagChanged 中通过 tag 枚举值比较来响应 WHIZBANG_DECK_ID 的变更。仅本地用户（IsLocalUser）需要存储套牌 ID——对手的 Whizbang 套牌 ID 对本地客户端无意义。此处的 `tag != GAME_TAG.WHIZBANG_DECK_ID` 是 enum_only 引用模式：不通过 HasTag/GetTag API，而是直接在 OnTagChanged 的 if-else 链中用枚举值做恒等比较。

行 1264 的 `if (tag <= GAME_TAG.WHIZBANG_DECK_ID)` 将该 tag 作为 OnTagChanged 中 if-else 链的分组边界标记，仅影响路由跳转，不是功能消费。

## 关联 tag

无明确关联 tag。WHIZBANG_DECK_ID 的消费代码独立，不与相邻的视觉类 tag（GLORIOUSGLOOP、MARK_OF_EVIL、HERO_POWER_DISABLED 等）有逻辑关联——它们只是共处于同一个 OnTagChanged if-else 链中。

## 值语义

**类型**：数值（推测为 deck ID 引用）

从名称和代码行为推断：值为整数，对应某个套牌模板的 ID。代码中仅消费 `change.newValue` 并存入 `LastGameData.WhizbangDeckID`，不校验值的范围或合法性。具体值域未在客户端代码中暴露。

dbf 无记录——纯运行时 tag。
