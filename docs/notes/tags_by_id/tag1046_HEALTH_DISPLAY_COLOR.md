# HEALTH_DISPLAY_COLOR (1046)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

控制卡牌生命值显示文本的颜色偏移。与 ENABLE_HEALTH_DISPLAY、HEALTH_DISPLAY、HEALTH_DISPLAY_NEGATIVE 协同工作，构成自定义生命值显示系统。

当实体启用自定义生命值显示（ENABLE_HEALTH_DISPLAY）时，Actor 读取 HEALTH_DISPLAY_COLOR 的值来决定生命值文本颜色的计算方式：

| 值 | 颜色逻辑 | 效果 |
|----|---------|------|
| 0 | `UpdateTextColor(num, num)` | 默认——绿色值与当前值相同 |
| 1 | `UpdateTextColor(num + 1, num)` | 正向偏移——文本颜色偏绿（比实际值多 1） |
| 2 | `UpdateTextColor(num - 1, num)` | 负向偏移——文本颜色偏红（比实际值少 1） |

两处消费代码分别在 `UpdateMinionStatsText()` 和 `UpdateArmorTextDisplay()` 中，确保随从和英雄的生命值/护甲显示都受此 tag 控制。

Card.cs 的 `OnTagsChanged()` 方法中将 HEALTH_DISPLAY_COLOR 与 HEALTH、ATK、ARMOR、HEALTH_DISPLAY、ENABLE_HEALTH_DISPLAY 归入同一组——这些 tag 的变化都会触发 UI 刷新。

### 值的来源

纯运行时 tag。dbf 无任何记录——不从卡牌静态配置下发。推测由服务端 power 脚本或 aura 在当前生命值需要定制显示颜色时动态设置。

### 生命周期

由服务端在需要定制生命值显示颜色时设置。无 dbf 记录，说明此 tag 是临时性的——很可能在特定 aura 或效果激活时设置，效果结束时清除。

## 代码引用

### Actor.cs — `UpdateMinionStatsText()` 生命值颜色（行：3214-3230）
```csharp
int tag = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY_COLOR);
if (tag == 0)
{
    this.UpdateTextColor(this.m_healthTextMesh, num, num);
    return;
}
if (tag == 1)
{
    this.UpdateTextColor(this.m_healthTextMesh, num + 1, num);
    return;
}
if (tag == 2)
{
    this.UpdateTextColor(this.m_healthTextMesh, num - 1, num);
    return;
}
```
在自定义生命值显示模式下，根据 HEALTH_DISPLAY_COLOR 的值偏移颜色参数。num 是经过 HEALTH_DISPLAY 和 HEALTH_DISPLAY_NEGATIVE 处理后的显示值。`UpdateTextColor` 的两个参数（从方法名推断）分别控制文本的绿色和红色分量——第一个参数影响绿色通道（越大越绿），第二个参数影响基值参照。

### Actor.cs — `UpdateArmorTextDisplay()` 护甲颜色（行：3725-3737）
```csharp
int tag = this.m_entity.GetTag(GAME_TAG.HEALTH_DISPLAY_COLOR);
if (tag == 0)
{
    this.UpdateTextColor(this.m_healthTextMesh, num3, num3);
}
else if (tag == 1)
{
    this.UpdateTextColor(this.m_healthTextMesh, num3 + 1, num3);
}
else if (tag == 2)
{
    this.UpdateTextColor(this.m_healthTextMesh, num3 - 1, num3);
}
```
与 `UpdateMinionStatsText()` 逻辑完全一致，应用于护甲文本显示。num3 是护甲的显示值，同样经过 HEALTH_DISPLAY/HEALTH_DISPLAY_NEGATIVE 处理。

### Card.cs — `OnTagsChanged()` UI 更新触发（行：2815-2821）
```csharp
else if (tag <= GAME_TAG.HEALTH_DISPLAY_COLOR)
{
    if (tag != GAME_TAG.ENABLE_HEALTH_DISPLAY && tag != GAME_TAG.HEALTH_DISPLAY_COLOR)
    {
        goto IL_72;
    }
    goto IL_6E;
}
```
在 OnTagsChanged 的 switch 逻辑中，HEALTH_DISPLAY_COLOR 和 ENABLE_HEALTH_DISPLAY 被归入触发 UI 刷新（`goto IL_6E` → `flag = true`）的分支。这表示当此 tag 值变化时，卡牌 UI 会被标记为需要更新。

### GAME_TAG.cs — 枚举定义（行：1455）
```csharp
HEALTH_DISPLAY_COLOR = 1046,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENABLE_HEALTH_DISPLAY | 920 | 前置条件：HEALTH_DISPLAY_COLOR 仅在 ENABLE_HEALTH_DISPLAY 启用时被读取；代码中两者嵌套在同一个 if 块中 |
| HEALTH_DISPLAY | 917 | 协同：自定义生命值显示值，与 HEALTH_DISPLAY_COLOR 的颜色偏移共同决定最终显示 |
| HEALTH_DISPLAY_NEGATIVE | 1047 | 协同：在 HEALTH_DISPLAY_COLOR 之前对显示值取负，影响颜色的基础参数 |
| HIDE_HEALTH | 682 | 前置：代码外层有 `!HasTag(HIDE_HEALTH)` 检查，隐藏生命值时不会读取此 tag |

## 值语义

**类型**：枚举（3 个值）

| 值 | 含义 |
|----|------|
| 0 | 默认颜色——文本颜色基于显示值本身，无偏移 |
| 1 | 正向偏移——绿色分量 +1，使生命值文本显得更绿（表示高于期望值） |
| 2 | 负向偏移——绿色分量 -1（等价红色分量更多），使生命值文本偏红（表示低于期望值） |
