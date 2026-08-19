# SHATTERED (4240)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 11 records (CARD_TAG.json 10 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 10 cards
> `_classify.py` → depth: standard, dbf_richness: normal
> 🔵 客户端可验证

## 机制

SHATTERED 是一个布尔关键词 tag，标记一个随从已经通过 Shatter 机制被永久摧毁。它是 Shatter 机制的后置状态标记（post-resolution state），对应的前置资格 tag 是 SHATTER (4239)：`IsShatterable()` 检查 `HasTag(GAME_TAG.SHATTER)`（是否可被碎裂），而 `IsHiddenShatter()` 检查 `IsShatterable() || HasTag(GAME_TAG.SHATTERED)`（是否可碎裂或已被碎裂）。从名称和代码模式推断，SHATTERED 在 Shatter 触发并结算后由服务端设置，作用类似 FORGE_REVEALED (3070) 之于 FORGE (2785)、PREPARE_REVEALED (4459) 之于 PREPARE (4354)。

Tag 在客户端有两处消费：

1. **隐藏实体可见性**：`Entity.IsHiddenShatter()` 中，如果一个实体被隐藏（对对手不可见）且控制者是被隐藏的玩家，那么拥有 SHATTERED tag（或可碎裂）会让这个隐藏实体绕过可见性限制。从名称推断，Shatter 结算后对手可以看到碎裂的实体。
2. **历史记录复制**：`HistoryInfo.CanDuplicateEntity()` 中，拥有 SHATTERED tag 的隐藏实体可以在游戏历史时间线中被复制，从而向对手暴露其身份。这与 Secret、FORGE_REVEALED、PREPARE_REVEALED 享受同等待遇。

写入方未在客户端代码中（无 SetTag 调用）。从名称和代码模式推断，tag 由服务端在 Shatter 结算时设置。

### 值的来源

部分卡牌在 dbf 中预置 SHATTERED=1（`_query_card_tag.py` 返回 10 张卡，全部 value=1）。推测这些是关联 Shatter 机制的卡牌或 Shatter 后生成的衍生物。运行时，tag 的值由服务端控制（客户端无写入代码）。

### 生命周期

- **写入**：推测由服务端在 Shatter 触发并结算后设置。客户端无 SetTag 调用。
- **读取**：`Entity.IsHiddenShatter()`（line 3871）和 `HistoryInfo.CanDuplicateEntity()`（line 75）。
- **对局中变化**：一旦设置为 1，从代码模式和名称推断不会再变回 0（与 FORGE_REVEALED 模式一致）。

## 代码引用

### Entity.cs — `IsHiddenShatter()`（行：3869-3872）

```csharp
// Token: 0x0601301C RID: 77852 RVA: 0x0011AC5E File Offset: 0x00118E5E
public bool IsHiddenSecret()
{
	return base.IsSecret() && this.IsHidden() && this.IsControlledByConcealedPlayer();
}

// Token: 0x0601301D RID: 77853 RVA: 0x0011AC78 File Offset: 0x00118E78
public bool IsHiddenForge()
{
	return (base.IsForgeable() || base.HasTag(GAME_TAG.FORGE_REVEALED)) && this.IsHidden() && this.IsControlledByConcealedPlayer();
}

// Token: 0x0601301E RID: 77854 RVA: 0x0011AC9F File Offset: 0x00118E9F
public bool IsHiddenShatter()
{
	return (base.IsShatterable() || base.HasTag(GAME_TAG.SHATTERED)) && this.IsHidden() && this.IsControlledByConcealedPlayer();
}

// Token: 0x0601301F RID: 77855 RVA: 0x0011ACC6 File Offset: 0x00118EC6
public bool IsHiddenPrepare()
{
	return (base.IsPrepareable() || base.HasTag(GAME_TAG.PREPARE_REVEALED)) && this.IsHidden() && this.IsControlledByConcealedPlayer();
}
```

判断"隐藏的 Shatter 实体"：实体被隐藏（对手视角不可见）时，如果它可碎裂或已被碎裂，则允许绕过隐藏限制。IsHiddenForge 和 IsHiddenPrepare 使用完全相同的模式。

### HistoryInfo.cs — `CanDuplicateEntity()`（行：73-76）

```csharp
// Token: 0x060053A3 RID: 21411 RVA: 0x002BFF00 File Offset: 0x002BE100
public bool CanDuplicateEntity(bool duplicateHiddenNonSecret, bool isEndOfHistory = false)
{
	return this.m_originalEntity != null
		&& this.m_originalEntity.GetLoadState() == Entity.LoadState.DONE
		&& (isEndOfHistory || !this.m_dontDuplicateUntilEnd)
		&& (!this.m_originalEntity.IsHidden()
			|| (GameUtils.IsEntityHiddenAfterCurrentTasklist(this.m_originalEntity)
				&& (this.m_originalEntity.IsSecret()
					|| (this.m_originalEntity.HasTag(GAME_TAG.FORGE_REVEALED)
						|| this.m_originalEntity.HasTag(GAME_TAG.SHATTERED)
						|| this.m_originalEntity.HasTag(GAME_TAG.PREPARE_REVEALED))
					|| duplicateHiddenNonSecret)));
}
```

在历史记录复制逻辑中，SHATTERED 与 FORGE_REVEALED、PREPARE_REVEALED 同组处理：拥有这些 tag 的隐藏实体允许被复制进游戏历史，从而向对手揭示其身份。

### EntityBase.cs — `IsShatterable()`（行：1234-1237）— 关联

```csharp
// Token: 0x060130CF RID: 78031 RVA: 0x0011B623 File Offset: 0x00119823
public bool IsForgeable()
{
	return this.HasTag(GAME_TAG.FORGE);
}

// Token: 0x060130D0 RID: 78032 RVA: 0x0011B630 File Offset: 0x00119830
public bool IsShatterable()
{
	return this.HasTag(GAME_TAG.SHATTER);
}

// Token: 0x060130D1 RID: 78033 RVA: 0x0011B63D File Offset: 0x0011983D
public bool IsPrepareable()
{
	return this.HasTag(GAME_TAG.PREPARE);
}
```

关联代码——展示 SHATTER (4239) 与 SHATTERED 的关系：`IsShatterable()` 读取 SHATTER（前置资格），`IsHiddenShatter()` 额外检查 SHATTERED（后置状态）。FORGE/FORGE_REVEALED 和 PREPARE/PREPARE_REVEALED 使用相同的两步模式。

### GAME_TAG.cs — 枚举定义（行：2223-2225）

```csharp
SHATTER = 4239,
SHATTERED,
```

SHATTERED 紧接 SHATTER (4239)，枚举隐式递增为 4240。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHATTER | 4239 | 前置资格 tag；`IsShatterable()` 检查它，SHATTERED 是其后置状态 |
| FORGE_REVEALED | 3070 | 相同模式：Forge 的后置状态 tag，在 IsHiddenForge 和 CanDuplicateEntity 中同组处理 |
| PREPARE_REVEALED | 4459 | 相同模式：Prepare 的后置状态 tag，在 IsHiddenPrepare 和 CanDuplicateEntity 中同组处理 |
| FORGE | 2785 | SHATTER 的同模式前置 tag（SHATTER→SHATTERED 对应 FORGE→FORGE_REVEALED） |
| PREPARE | 4354 | SHATTER 的同模式前置 tag（SHATTER→SHATTERED 对应 PREPARE→PREPARE_REVEALED） |

## 值语义

**类型**：Boolean

| 值 | 含义 |
|----|------|
| 0 | 未 Shatter / Shatter 未结算 |
| 1 | 已 Shatter（Shatter 结算后的永久状态） |

所有 10 条 CARD_TAG 记录均为 value=1，无 isReferenceTag 或 isPowerKeywordTag 记录。

## dbf

- **KEYWORD_TEXT.json**：1 条记录（m_ID=372，`GLOBAL_KEYWORD_SHATTERED`），作为关键词注册，tooltipInitOrder=9801。
- **CARD_TAG.json**：10 张卡牌携带 SHATTERED=1（推测这些卡牌关联 Shatter 机制或为 Shatter 后生成的衍生物）。
