# MILL_SPELL_OVERRIDE (3854)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

MILL_SPELL_OVERRIDE 是 DRAW_SPELL_OVERRIDE (3841) 的对应 tag，用于覆盖默认的"烧牌"（mill——牌库满时抽牌导致卡牌被摧毁）动画。其值同样被用作 SpellType 枚举索引来查找并播放自定义法术特效。

使用模式与 DRAW_SPELL_OVERRIDE 完全一致：先通过 HasTag 检查是否存在覆盖，再通过 GetTag 读取具体的 SpellType 值，然后通过 `actor.GetSpell((SpellType)tag)` 获取特效。

### 值的来源

推测由服务端设置。dbf 无记录。

### 生命周期

客户端读取 tag 值作为 SpellType 索引。推测在效果持续期间不变。

## 代码引用

### Card.cs — 烧牌动画覆盖（行 9010-9016）

```csharp
object obj = this.GetController() != null && this.GetController().HasTag(GAME_TAG.MILL_SPELL_OVERRIDE);
Spell spell = null;
object obj2 = obj;
if (obj2 != null)
{
	int tag = this.GetController().GetTag(GAME_TAG.MILL_SPELL_OVERRIDE);
	spell = this.m_actor.GetSpell((SpellType)tag);
	if (spell == null)
	{
		Debug.LogError("No spell");
```

在烧牌流程中，检查控制器实体上的 MILL_SPELL_OVERRIDE tag，值用作 SpellType 查找对应特效。模式与 DRAW_SPELL_OVERRIDE 完全一致（HasTag 检查 + GetTag 读取 + GetSpell 查找）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DRAW_SPELL_OVERRIDE | 3841 | 功能对称——DRAW 覆盖抽牌动画，MILL 覆盖烧牌动画，使用模式完全相同（HasTag + GetTag → SpellType） |

## 值语义

**类型**：枚举（SpellType 索引）

| 值 | 含义 |
|----|------|
| 0 | 无覆盖——使用默认烧牌动画 |
| >0 | SpellType 枚举值——客户端查找对应法术特效 |

## dbf

无记录。值为服务端动态设置。
