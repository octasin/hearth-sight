# COMBO_ACTIVE (266)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

COMBO_ACTIVE 是挂在 Player 实体上的布尔 tag，标记当前玩家的 Combo 关键词是否处于激活状态。Combo 是潜行者的核心机制：如果本回合已经使用过一张其他卡牌，Combo 卡牌将触发额外效果。COMBO_ACTIVE 在玩家打出第一张卡牌后被服务端设为 1，回合结束时重置。

客户端通过 `HasTag(GAME_TAG.COMBO_ACTIVE)` 查询激活状态，并缓存到 `m_realTimeComboActive` 布尔字段。当 tag 值变化时，Player 遍历手牌中所有卡牌和英雄技能卡牌，调用 `UpdateActorState(false)` 刷新视觉高亮——推测 Combo 卡牌在 Combo 激活时会显示黄色高亮边框等视觉反馈，提示玩家 Combo 效果可用——`UpdateActorState` 的具体视觉逻辑未在调用点代码中展开。

写入方未在客户端代码中——tag 值完全由服务端控制。

### 值的来源

服务端写入。客户端仅读取和响应式刷新 UI。

### 生命周期

服务端在玩家打出第一张卡牌后设置 tag=1（激活），回合结束时重置为 0。客户端通过两个路径读取：(1) `IsComboActive()` — 通过 HasTag 实时查询；(2) `IsRealTimeComboActive()` — 读取缓存的 `m_realTimeComboActive` 字段（在 `SetRealTimeComboActive` 中更新）。tag 变更时，Player 更新所有手牌和英雄技能卡牌的 actor 状态。

## 代码引用

### Player.cs — `IsComboActive()`（行：354-357）

```csharp
public bool IsComboActive()
{
    return base.HasTag(GAME_TAG.COMBO_ACTIVE);
}
```

Player 暴露的 Combo 激活状态查询接口。返回布尔值——true 表示 Combo 可用。其他系统通过此方法判断是否触发 Combo 效果。

### Player.cs — `InitRealTimeValues()`（行：390-400）

```csharp
if (name != GAME_TAG.COMBO_ACTIVE)
{
    if (name == GAME_TAG.TEMP_RESOURCES)
    {
        this.SetRealTimeTempMana(tag.Value);
    }
}
else
{
    this.SetRealTimeComboActive(tag.Value);
}
```

Player 初始化时从网络 tag 列表批量加载。COMBO_ACTIVE 和 TEMP_RESOURCES 被单独处理——COMBO_ACTIVE 调用 `SetRealTimeComboActive(tag.Value)` 设置缓存值。

### Player.cs — `OnRealTimeTagChanged()`（行：1020-1029）

```csharp
if (tag <= GAME_TAG.COMBO_ACTIVE)
{
    if (tag != GAME_TAG.PLAYSTATE)
    {
        if (tag != GAME_TAG.COMBO_ACTIVE)
        {
            return;
        }
        this.SetRealTimeComboActive(change.Value);
        return;
    }
```

实时 tag 变更监听：当 COMBO_ACTIVE 变化时，立即更新 `m_realTimeComboActive` 缓存。

### Player.cs — `OnTagChanged()` 手牌刷新（行：1120-1134）

```csharp
if (tag != GAME_TAG.COMBO_ACTIVE)
{
    return;
}
foreach (Card card in this.GetHandZone().GetCards())
{
    card.UpdateActorState(false);
}
Entity heroPower = this.GetHeroPower();
if (heroPower != null)
{
    heroPower.GetCard().UpdateActorState(false);
    return;
}
```

COMBO_ACTIVE 变更后，遍历所有手牌卡牌调用 `UpdateActorState(false)`——刷新 Combo 卡牌的视觉高亮。同时更新英雄技能卡牌的 actor 状态（英雄技能也可能是 Combo 相关卡）。

## dbf 数据

无 dbf 记录——COMBO_ACTIVE 是纯运行时 Player tag，值由服务端在对局中动态设置。

## 值语义

**类型**：布尔（0/1）。0 = Combo 未激活，1 = Combo 激活（本回合已使用过其他卡牌）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COMBO | 202 | 同机制——Combo 关键词本体，挂在卡牌上；COMBO_ACTIVE 是 Player 级别的激活状态 |
| TEMP_RESOURCES | 3 | 同属 InitRealTimeValues 中单独处理的 Player 实时 tag |
| PLAYSTATE | 4 | 同属 OnRealTimeTagChanged 中与 COMBO_ACTIVE 并列处理的 Player tag |
