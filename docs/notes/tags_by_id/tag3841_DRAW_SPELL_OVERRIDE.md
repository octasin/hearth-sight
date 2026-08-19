# DRAW_SPELL_OVERRIDE (3841)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

DRAW_SPELL_OVERRIDE 是一个在控制器（Player）实体上的 tag，其值用于覆盖默认的抽牌动画，指定一个自定义的 Spell 类型来播放。当玩家有抽牌覆盖效果时，客户端读取此 tag 的数值，将其作为 `SpellType` 枚举值来查找并播放对应的法术特效。

此 tag 在三个抽牌场景中使用：
1. **DrawFriendCard** — 己方抽牌
2. **DrawUnknownOpponentCard** — 对方抽未知牌
3. **RevealDrawnOpponentCard** — 揭示对方抽到的牌

三个场景的模式相同：先通过 HasTag 检查是否存在覆盖，再通过 GetTag 读取具体的 SpellType 值，然后通过 `actor.GetSpell((SpellType)tag)` 获取并播放对应特效。仅在己方抽牌时应用覆盖（对方抽牌时 flag 固定为 false）。

### 值的来源

推测由服务端在特定效果激活时设置。dbf 无记录——值为运行时动态标记。

### 生命周期

客户端读取 tag 值用作 SpellType 索引。推测值在效果持续期间不变，效果结束后可能被清除。

## 代码引用

### Card.cs — `DrawFriendCard()` 协程（行 8311-8324）

```csharp
bool flag = this.GetController() != null && this.GetController().HasTag(GAME_TAG.DRAW_SPELL_OVERRIDE);
if (srcDeck.GetController().GetSide() == global::Player.Side.OPPOSING)
{
	flag = false;
}
Spell spell = null;
if (flag)
{
	int tag = this.GetController().GetTag(GAME_TAG.DRAW_SPELL_OVERRIDE);
	spell = this.m_actor.GetSpell((SpellType)tag);
	if (spell == null)
	{
		Debug.LogError("No spell");
	}
}
```

己方抽牌时，检查控制器实体上的 DRAW_SPELL_OVERRIDE tag，读取其值作为 SpellType 获取对应的法术特效。

### Card.cs — `DrawUnknownOpponentCard()` 协程（行 8500-8509）

```csharp
bool hasDrawOverride = this.GetController() != null && this.GetController().HasTag(GAME_TAG.DRAW_SPELL_OVERRIDE);
if (srcDeck.GetController().GetSide() == global::Player.Side.FRIENDLY)
{
	hasDrawOverride = false;
}
Spell spell = null;
if (hasDrawOverride)
{
	int tag = this.GetController().GetTag(GAME_TAG.DRAW_SPELL_OVERRIDE);
	spell = this.m_actor.GetSpell((SpellType)tag);
```

与 DrawFriendCard 对称——抽对方未知牌时同样检查覆盖。

### Card.cs — `RevealDrawnOpponentCard()` 协程（行 8659-8668）

```csharp
bool hasDrawOverride = this.GetController() != null && this.GetController().HasTag(GAME_TAG.DRAW_SPELL_OVERRIDE);
if (srcDeck.GetController().GetSide() == global::Player.Side.FRIENDLY)
{
	hasDrawOverride = false;
}
Spell spell = null;
if (hasDrawOverride)
{
	int tag = this.GetController().GetTag(GAME_TAG.DRAW_SPELL_OVERRIDE);
	spell = this.m_actor.GetSpell((SpellType)tag);
```

揭示对方牌时同样模式——三次调用完全一致。

## 关联 tag

无明确关联 tag。此 tag 独立使用于抽牌动画覆盖场景。

## 值语义

**类型**：枚举（SpellType 索引）

| 值 | 含义 |
|----|------|
| 0 | 无覆盖——使用默认抽牌动画 |
| >0 | SpellType 枚举值——客户端查找对应法术特效播放 |

dbf 无记录——值由服务端动态设置。

## dbf

无记录。
