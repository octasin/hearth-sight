# BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX (3661)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

此 tag 用于抑制酒馆战棋中"发现"（Discover）选择界面的"对子/三连候选人"视觉特效。在酒馆战棋的发现流程中，如果选择池中的某张卡牌是玩家的"对子候选人"（Pair Candidate）或"三连候选人"（Triple Candidate），客户端通常会在该卡牌上播放特殊的高亮/边框特效（如金色闪光），提示玩家这张卡牌可以帮助凑对或三连。

当发现来源实体携带 `BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX` 时，客户端跳过这些候选人特效的播放——即使选择池中的卡牌确实是对子/三连候选人，也不会显示视觉提示。这用于某些特殊发现场景（如特定英雄技能触发的发现），在这些场景中显示对子/三连提示可能造成误解或视觉干扰。

此 tag 设置在发现来源实体上（而非候选卡牌上），影响的是整个发现选择流程的视觉行为。

### 值的来源

dbf 静态配置（`CARD_TAG` 表，2 条记录，值均为 1）。写入方为数据配置。

### 生命周期

对局中不变。在发现来源实体创建时从 dbf 加载。

## 代码引用

### ChoiceCardMgr.cs — 发现选择特效抑制（行：1491）
```csharp
bool flag3 = true;
ChoiceCardMgr.ChoiceState choiceStateForPlayer = this.GetChoiceStateForPlayer(GameState.Get().GetFriendlyPlayerId());
if (choiceStateForPlayer != null)
{
	Entity entity2 = GameState.Get().GetEntity(choiceStateForPlayer.m_sourceEntityId);
	if (entity2 != null)
	{
		flag3 = !entity2.HasTag(GAME_TAG.BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX);
	}
}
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
```

行 1491：从选择状态中获取发现来源实体，检查其是否携带此 tag。`flag3 = !HasTag(...)`——若来源实体有此 tag，flag3 为 false，后续的候选人特效播放代码被跳过。否则（flag3 为 true），依次检查选择卡牌是否为三连候选人（`BACON_TRIPLE_CANDIDATE`）、对子候选人（`BACON_PAIR_CANDIDATE`）、双打队友三连候选人（`BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE`），并播放对应的特效法术。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIPLE_CANDIDATE | 1460 | 被抑制的特效之一——选中卡牌的三连候选人视觉提示 |
| BACON_PAIR_CANDIDATE | 3031 | 被抑制的特效之一——选中卡牌的对子候选人视觉提示 |
| BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE | 3145 | 被抑制的特效之一——双打队友的三连候选人视觉提示 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1（HasTag 为 true） | 禁用此发现的对子/三连候选人视觉特效 |
| 0 或未设置（HasTag 为 false） | 正常显示候选人视觉特效 |

dbf 中 2 条记录全部为值 1。
