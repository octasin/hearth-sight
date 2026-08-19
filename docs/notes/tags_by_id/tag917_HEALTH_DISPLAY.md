# HEALTH_DISPLAY (917)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 1 条记录 (CARD_TAG.json 1) | `_query_card_tag.py` → 1 card
> 🔵 客户端可验证

## 机制

HEALTH_DISPLAY 是自定义生命值显示 tag。当实体同时拥有 ENABLE_HEALTH_DISPLAY (920) tag 时，客户端用 HEALTH_DISPLAY 的值替代正常的（生命值 - 伤害）计算结果来显示。

工作流程：(1) 检查 ENABLE_HEALTH_DISPLAY 开关；(2) 读取 HEALTH_DISPLAY 值作为显示数字；(3) 若 HEALTH_DISPLAY_NEGATIVE (1047) 存在则取反；(4) 若 HEALTH_DISPLAY_COLOR (1046) 非零则用指定颜色。

代码在两个上下文中使用：Actor.cs 的 `UpdateMinionHealthText()`（标准路径）和 dormant 恢复路径（`GetCachedTagForDormant`），确保休眠随从唤醒后也正确显示。Card.cs 的 tag 变更链中 HEALTH_DISPLAY 与 ARMOR 并列，变更时触发 UI 刷新。

CARD_TAG 中仅 1 条记录（cardId 39134），值=1。

## 代码引用

### Actor.cs — 标准生命值更新（行：3207-3221）
```csharp
if (this.m_entity.HasTag(GAME_TAG.ENABLE_HEALTH_DISPLAY))
{
	int num = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY);
	if (this.m_entity.HasTag(GAME_TAG.HEALTH_DISPLAY_NEGATIVE))
	{
		num = -num;
	}
	int tag = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY_COLOR);
	if (tag == 0)
	{
		this.UpdateTextColor(this.m_healthTextMesh, num, num);
		return;
	}
```
当 ENABLE_HEALTH_DISPLAY 存在时，用 HEALTH_DISPLAY 替代正常生命值计算。HEALTH_DISPLAY_NEGATIVE 控制正负反转，HEALTH_DISPLAY_COLOR=0 时使用默认颜色。

### Actor.cs — dormant 恢复路径（行：3718-3731）
```csharp
if (this.m_entity.HasTag(GAME_TAG.ENABLE_HEALTH_DISPLAY))
{
	num3 = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY);
	if (this.m_entity.HasTag(GAME_TAG.HEALTH_DISPLAY_NEGATIVE))
	{
		num3 = -num3;
	}
	int tag = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY_COLOR);
	if (tag == 0)
	{
		this.UpdateTextColor(this.m_healthTextMesh, num3, num3);
	}
```
同样的逻辑在 dormant 恢复上下文中——通过 `GetCachedTagForDormant` 恢复 tag 值后，检查 ENABLE_HEALTH_DISPLAY 并读取 HEALTH_DISPLAY 覆盖显示值。

### Card.cs — tag 变更通知链（行：2808）
```csharp
if (tag != GAME_TAG.ARMOR && tag != GAME_TAG.HEALTH_DISPLAY)
{
	goto IL_72;
}
goto IL_6E;
```
HEALTH_DISPLAY 变更时触发 `IL_6E` 路径（生命值文字刷新），与 ARMOR 同级别处理。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENABLE_HEALTH_DISPLAY | 920 | 开关——必须先有此 tag，HEALTH_DISPLAY 值才生效 |
| HEALTH_DISPLAY_NEGATIVE | 1047 | 负号——存在时将 HEALTH_DISPLAY 值取反显示 |
| HEALTH_DISPLAY_COLOR | 1046 | 颜色——非零时指定自定义显示颜色 |

## 值语义

**类型**：整数（自定义显示值）

| 值 | 含义 |
|----|------|
| 1 | 仅有的 CARD_TAG 记录值——该卡牌显示 1 点生命值 |
| 其他值 | 自定义生命值显示数字（由服务端动态设置） |

## dbf 数据

CARD_TAG 中 1 条记录（cardId 39134），值=1。同一卡牌也配置了 ENABLE_HEALTH_DISPLAY=1。
