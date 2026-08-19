# LOCK_VISUAL (4414)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 2 files, 2 call sites | depth: standard
> `_classify.py` → dbf: 3 records (CARD_TAG) | card_tag: 3 cards
> dbf_richness: normal

## 机制

此 tag 控制卡牌是否显示"锁定"视觉效果。当卡牌带有此 tag 时，界面上该卡牌呈现锁定状态——通常表现为灰暗色调、不可拖拽、有锁定图标覆盖等。

锁定状态的视觉表现由关联的 `LOCK_VISUAL_STATE` tag 控制具体显示哪种锁定样式。`EntityBase.HasLockVisual()` 封装了对 `LOCK_VISUAL` tag 的查询，供 UI 层判断是否渲染锁定效果。在 Card 的 `OnTagChanged` 中，`LOCK_VISUAL` 或 `LOCK_VISUAL_STATE` 的变化会触发卡牌 Actor 的视觉效果刷新。

### 值的来源

dbf 中 3 条 CARD_TAG 记录——静态配置到特定卡牌。也可能由服务端运行时设置。

### 生命周期

卡牌加载时从 dbf 读取或运行时由服务端动态设置。会随对局状态变化（如满足条件解锁）。

## 代码引用

### EntityBase.cs — `HasLockVisual()`（行 220）

```csharp
public bool HasLockVisual()
{
    return this.HasTag(GAME_TAG.LOCK_VISUAL);
}
```

便捷查询方法，供 UI/交互层判断实体是否应显示锁定效果。

### Card.cs — OnTagChanged handler（行 3490）

```csharp
else if (tag <= GAME_TAG.PREPARE_REVEALED)
{
    if (tag - GAME_TAG.LOCK_VISUAL <= 1)
    {
        goto IL_817;
    }
    if (tag != GAME_TAG.PREPARE_REVEALED)
    {
        goto IL_A24;
    }
```

在 OnTagChanged 中，范围检查 `tag - GAME_TAG.LOCK_VISUAL <= 1` 覆盖两个 tag：`LOCK_VISUAL` (0) 和 `LOCK_VISUAL_STATE` (1)。任一变化时跳转到 `IL_817` 进入 Actor 的视觉效果更新路径。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOCK_VISUAL_STATE | 4415 | 同一 OnTagChanged 分支——控制具体锁定状态样式，LOCK_VISUAL 是开关 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不显示锁定视觉效果 |
| 1 | 显示锁定视觉效果（具体样式由 LOCK_VISUAL_STATE 决定） |
