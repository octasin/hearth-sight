# SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT (4213)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 3 records (CARD_TAG.json) | `_query_card_tag.py` → 3 cards
> 🔵 客户端可验证

## 机制

此 tag 控制 Immolate（献祭）视觉特效是否对对手显示。当一张卡牌拥有此 tag 时，其 Immolate 特效（燃烧动画）在对手视角中被隐藏，仅对卡牌拥有者可见。

客户端在两个位置消费此 tag：
1. **视觉抑制**：`Actor.UpdateImmolating()` 中，检查当前卡牌是否在对手侧且拥有此 tag——若是，则完全跳过 Immolate 特效的更新和播放
2. **Tag 变更响应**：当此 tag 自身从 1 变为 0 时，重新检查 `IMMOLATESTAGE` 的值以确定应该播放哪个阶段的 Immolate 特效——因为之前的抑制可能跳过了某些阶段

在 Entity 的 tag 变更处理中（OnTagChanged 相关逻辑），此 tag 的变更被显式排除在一般 tag 处理流程之外，走专门的 Immolate 特效更新路径。

## 代码引用

### Actor.cs — `UpdateImmolating()`（行：5634-5648）

```csharp
Entity entity = card.GetEntity();
if (entity != null)
{
	bool flag = entity.HasTag(GAME_TAG.SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT);
	if (card.GetControllerSide() == Player.Side.OPPOSING && flag)
	{
		return;
	}
}
if (tagChanged == GAME_TAG.SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT && newValue == 0)
{
	if (entity == null)
	{
		return;
	}
	int tag = entity.GetTag(GAME_TAG.IMMOLATESTAGE);
	if (tag == 3)
	{
		component.SendEvent("Birth");
		return;
	}
	if (tag == 2)
	{
		component.SendEvent("Stage02");
		return;
	}
	if (tag == 1)
	{
		component.SendEvent("Stage03");
		...
```

核心逻辑分为两部分：
1. **抑制检查**（第 5634-5638 行）：如果卡牌在对手侧且拥有此 tag → 直接返回，不播放任何 Immolate 特效
2. **恢复检查**（第 5640-5648 行）：如果此 tag 刚刚变为 0 且 `IMMOLATESTAGE` 已有值 → 根据当前阶段触发对应的特效事件（Birth / Stage02 / Stage03），恢复之前被抑制的特效显示

### Entity.cs — Tag 变更分发（行：1180）

```csharp
else if (tag != GAME_TAG.SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT)
{
	if (tag - GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 > 2)
	{
		...
```

在 Entity 的 tag 变更处理中，`SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT` 被排除在一般 tag 处理分支之外。此 tag 的变更走专门的 `UpdateImmolating()` 路径处理，而非通用的 UI 更新路径。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMOLATESTAGE | 2600 | `UpdateImmolating()` 在此 tag 取消抑制后读取 `IMMOLATESTAGE` 来确定播放哪个阶段的 Immolate 特效（值 1/2/3 对应不同阶段） |

## 值语义

**类型**：布尔（0/1）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常显示——对手可以看到 Immolate 特效 |
| 1 | 对对手隐藏——Immolate 特效仅拥有者可见 |

dbf 中 3 张卡的值均为 1。

## dbf

CARD_TAG.json 中 3 条记录，3 张不同卡牌（cardIds 115635, 115638, 115640），值均为 1。这些卡拥有 Immolate 效果但出于设计原因需要对对手隐藏燃烧动画（推测为避免暴露手牌信息或减少视觉干扰）。
