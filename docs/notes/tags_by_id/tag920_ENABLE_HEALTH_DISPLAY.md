# ENABLE_HEALTH_DISPLAY (920)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 1 条记录 (CARD_TAG.json 1) | `_query_card_tag.py` → 1 card
> 🔵 客户端可验证

## 机制

ENABLE_HEALTH_DISPLAY 是自定义生命值显示的开关 tag。当实体拥有此 tag 时，客户端启用自定义显示模式——不显示正常的（生命值 - 伤害）计算结果，改为读取 HEALTH_DISPLAY (917) 的值来显示。

此 tag 作为功能开关，只判断存在性（HasTag），不读取具体数值。配合 tag：HEALTH_DISPLAY 提供显示值，HEALTH_DISPLAY_NEGATIVE (1047) 控制正负反转，HEALTH_DISPLAY_COLOR (1046) 提供自定义颜色。

代码在两个上下文中检查此 tag：Actor.cs 的标准更新和 dormant 恢复路径，确保一致性。Card.cs 的 tag 变更链中与 HEALTH_DISPLAY_COLOR 并列——任一变更都触发 UI 刷新。

CARD_TAG 中仅 1 条记录（cardId 39134），值=1——同一张卡牌也配置了 HEALTH_DISPLAY=1。

## 代码引用

### Actor.cs — 标准生命值更新（行：3207-3208）
```csharp
if (this.m_entity.HasTag(GAME_TAG.ENABLE_HEALTH_DISPLAY))
{
	int num = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY);
```
HasTag 检查作为门控——只有此 tag 存在时才走自定义生命值显示分支。

### Actor.cs — dormant 恢复路径（行：3718-3720）
```csharp
if (this.m_entity.HasTag(GAME_TAG.ENABLE_HEALTH_DISPLAY))
{
	num3 = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY);
```
在 dormant 恢复的 tag 刷新路径中，同样先检查 ENABLE_HEALTH_DISPLAY 存在性再读取 HEALTH_DISPLAY。

### Card.cs — tag 变更通知链（行：2817）
```csharp
if (tag != GAME_TAG.ENABLE_HEALTH_DISPLAY && tag != GAME_TAG.HEALTH_DISPLAY_COLOR)
{
	goto IL_72;
}
```
ENABLE_HEALTH_DISPLAY 与 HEALTH_DISPLAY_COLOR 并列——变更时触发 tag 变更处理（非跳过路径），确保 UI 刷新。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALTH_DISPLAY | 917 | 自定义生命值——ENABLE_HEALTH_DISPLAY 为开关，HEALTH_DISPLAY 为实际显示值 |
| HEALTH_DISPLAY_NEGATIVE | 1047 | 负号——存在时将 HEALTH_DISPLAY 值取反显示 |
| HEALTH_DISPLAY_COLOR | 1046 | 颜色——非零时指定自定义显示颜色，与 ENABLE_HEALTH_DISPLAY 在 Card.cs 同一条变更链中 |

## 值语义

**类型**：布尔（开关）

| 值 | 含义 |
|----|------|
| 0 | 禁用自定义生命值显示——使用正常生命值-伤害计算（默认） |
| 1 | 启用自定义生命值显示——读取 HEALTH_DISPLAY 值替代正常计算，仅有的 CARD_TAG 记录值为 1 |

## dbf 数据

CARD_TAG 中 1 条记录（cardId 39134），值=1。同一卡牌也配置了 HEALTH_DISPLAY=1。
