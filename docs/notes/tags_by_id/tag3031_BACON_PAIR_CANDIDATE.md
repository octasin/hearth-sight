# BACON_PAIR_CANDIDATE (3031)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_PAIR_CANDIDATE 标记酒馆战棋中一张随从是否即将凑成对子（即手牌中已有一张相同随从，再购买一张即可合成金色）。与 BACON_TRIPLE_CANDIDATE（即将凑成三连）不同，PAIR_CANDIDATE 用于标记"对子"阶段——已有两张相同随从时，第三张标记为三连候选，而第二张标记为配对候选。

在 `ChoiceCardMgr` 的发现/选择卡牌视觉效果中，如果实体拥有 BACON_PAIR_CANDIDATE tag，则激活 `SpellType.BACON_PAIR_CANDIDATE` 法术特效——在商店的发现卡牌上方显示一个"对子"的视觉提示。该 tag 与 BACON_TRIPLE_CANDIDATE、BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE、BACON_DUO_PAIR_CANDIDATE_TEAMMATE 并列检查——四个 tag 分别触发不同的视觉特效，覆盖了单人和双人模式下的对子/三连候选提示。

dbf 中无此 tag 的记录，值为运行时由服务端在商店刷新/手牌变化时动态设置。

### 值的来源

推测由服务端根据玩家手牌和商店中的随从匹配结果写入实体。写入方未在客户端代码中。

### 生命周期

在商店刷新或手牌变化时被服务端设置/清除。在 `ChoiceCardMgr` 渲染发现卡牌时被检查以触发视觉效果。

## 代码引用

### ChoiceCardMgr.cs — 发现卡牌候选特效（行：1494-1512）

```csharp
if (flag3)
{
	if (entity.HasTag(GAME_TAG.BACON_TRIPLE_CANDIDATE))
	{
		actor.ActivateSpellBirthState(SpellType.BACON_TRIPLE_CANDIDATE);
	}
	if (entity.HasTag(GAME_TAG.BACON_PAIR_CANDIDATE))
	{
		actor.ActivateSpellBirthState(SpellType.BACON_PAIR_CANDIDATE);
	}
	if (entity.HasTag(GAME_TAG.BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE))
	{
		actor.ActivateSpellBirthState(SpellType.BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE);
	}
	if (entity.HasTag(GAME_TAG.BACON_DUO_PAIR_CANDIDATE_TEAMMATE))
	{
		actor.ActivateSpellBirthState(SpellType.BACON_DUO_PAIR_CANDIDATE_TEAMMATE);
	}
}
```

**消费代码**：四个并列的 HasTag 检查——BACON_PAIR_CANDIDATE 是单人模式的对子候选标记。`flag3` 前置条件（与 `BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX` 相关）控制是否允许显示候选特效。每个 tag 激活对应的法术出生状态来显示视觉提示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIPLE_CANDIDATE | 1460 | 同代码块——三连候选标记，与 PAIR_CANDIDATE 并列覆盖单人模式的对子/三连提示 |
| BACON_DUO_PAIR_CANDIDATE_TEAMMATE | 3146 | 同代码块——双人模式下的队友对子候选标记 |
| BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE | 3145 | 同代码块——双人模式下的队友三连候选标记 |
| BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX | 3661 | 同方法前置条件——控制是否显示候选特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该随从即将凑成对子——在商店发现界面展示配对候选视觉提示 |
| 0 / 无此 tag | 普通随从，无对子提示 |
