# HEALTH_DISPLAY_NEGATIVE (1047)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

HEALTH_DISPLAY_NEGATIVE 是自定义生命值显示系统的子 tag。当实体启用了自定义生命值显示（ENABLE_HEALTH_DISPLAY = 920）时，若实体同时拥有 HEALTH_DISPLAY_NEGATIVE，则将 HEALTH_DISPLAY 的显示值取负。

具体逻辑：代码先读取 HEALTH_DISPLAY 的值存为 `num`，然后检查 `HasTag(HEALTH_DISPLAY_NEGATIVE)`——若为真，执行 `num = -num`。之后再根据 HEALTH_DISPLAY_COLOR 调整颜色偏移。

两处消费代码分别在 `UpdateMinionStatsText()` 和 `UpdateArmorTextDisplay()` 中，逻辑完全一致——意味着 HEALTH_DISPLAY_NEGATIVE 同时影响随从生命值和英雄护甲的自定义显示。

纯运行时 tag——dbf 无任何记录。推测由服务端在需要显示负向生命值（如某些效果将生命值视为负值来触发特殊 UI 呈现）时动态设置。

### 值的来源

纯运行时——dbf 无记录。推测由服务端 power 脚本或 aura 设置，客户端不写入。

### 生命周期

临时性标记——推测在需要负向显示的效果激活时设置，效果结束时清除。

## 代码引用

### Actor.cs — `UpdateMinionStatsText()` 取负（行：3210-3212）
```csharp
int num = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY);
if (this.m_entity.HasTag(GAME_TAG.HEALTH_DISPLAY_NEGATIVE))
{
    num = -num;
}
int tag = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY_COLOR);
```
在自定义生命值显示模式下，读取 HEALTH_DISPLAY 的值后，若 HEALTH_DISPLAY_NEGATIVE 存在则将数值取反。取反后的值才传入 UpdateTextColor 进行颜色计算。

### Actor.cs — `UpdateArmorTextDisplay()` 取负（行：3721-3723）
```csharp
num3 = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY);
if (this.m_entity.HasTag(GAME_TAG.HEALTH_DISPLAY_NEGATIVE))
{
    num3 = -num3;
}
int tag = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY_COLOR);
```
护甲显示中的取负逻辑与随从生命值完全一致。HEALTH_DISPLAY_NEGATIVE 统一应用于两类实体的自定义显示。

### GAME_TAG.cs — 枚举定义（行：1457）
```csharp
HEALTH_DISPLAY_NEGATIVE,
```
紧邻 HEALTH_DISPLAY_COLOR (1046) 和 HEALTH_DISPLAY (917)，三者同属自定义生命值显示 tag 组。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENABLE_HEALTH_DISPLAY | 920 | 前置条件：HEALTH_DISPLAY_NEGATIVE 仅在 ENABLE_HEALTH_DISPLAY 为真时被读取 |
| HEALTH_DISPLAY | 917 | 协同：HEALTH_DISPLAY_NEGATIVE 对 HEALTH_DISPLAY 的值取负 |
| HEALTH_DISPLAY_COLOR | 1046 | 协同：取负后的值传入 HEALTH_DISPLAY_COLOR 的颜色偏移计算 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 不取负——HEALTH_DISPLAY 值按原值显示 |
| 1 | 取负——HEALTH_DISPLAY 值乘以 -1 后显示 |
