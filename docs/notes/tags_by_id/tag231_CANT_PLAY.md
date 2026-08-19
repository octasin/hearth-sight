# CANT_PLAY (231)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call site
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见

## 机制

CANT_PLAY 推测标记**卡牌/随从无法被打出**。客户端中的唯一引用在 `GameState.PreprocessRealTimeTagChange()` 中——此方法在 tag 变化进入正式处理前做预处理过滤，CANT_PLAY 的 tag 变化被包含在预处理列表中（与 PLAYSTATE、WAIT_FOR_PLAYER_RECONNECT_PERIOD 并列）。

此 tag 属于 CANT_* 系列限制 tag 之一（CANT_DISCARD、CANT_DRAW、CANT_ATTACK 等），这些 tag 的核心判定逻辑在服务端。客户端的 enum_only 引用仅为 tag 变化预处理中的过滤条件——确保 CANT_PLAY 变更走实时预处理路径。

## 代码引用

### GameState.cs — `PreprocessRealTimeTagChange()`（行：1368）
```csharp
private void PreprocessRealTimeTagChange(global::Entity entity, Network.HistTagChange change)
{
	GAME_TAG tag = (GAME_TAG)change.Tag;
	if (tag != GAME_TAG.PLAYSTATE)
	{
		if (tag != GAME_TAG.CANT_PLAY)
		{
			if (tag != GAME_TAG.WAIT_FOR_PLAYER_RECONNECT_PERIOD)
			{
				return;
			}
```
在 tag 变化预处理中，CANT_PLAY 是少数几个进入实时预处理路径的 tag 之一（与 PLAYSTATE 和 WAIT_FOR_PLAYER_RECONNECT_PERIOD 并列）。其他 tag 的变化在此方法中提前 `return` 跳过预处理。此引用是 enum_only 模式——仅比较 `tag != GAME_TAG.CANT_PLAY`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYSTATE | — | 同方法中同级判断（GameState.cs:1366），同为实时预处理 tag |
| WAIT_FOR_PLAYER_RECONNECT_PERIOD | — | 同方法中下级判断（GameState.cs:1370），同为实时预处理 tag |
| CANT_DISCARD | 230 | 相邻枚举值（行 887），同为 CANT_* 限制系列 |
| CANT_DRAW | 232 | 相邻枚举值（行 883），同为 CANT_* 限制系列 |
| CANT_ATTACK | 227 | 邻近枚举值（行 889），同为 CANT_* 限制系列 |

## 值语义

**类型**：布尔（推测）

客户端代码仅做 `tag != GAME_TAG.CANT_PLAY` 的比较作为预处理过滤，不读取其值。dbf 无记录——纯运行时 tag，值由服务端控制。推测值 1 表示"无法打出"激活。
