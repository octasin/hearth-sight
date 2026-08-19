# ZONE (49)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 18 files, 36 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> depth: deep

## 机制

ZONE 是实体最基础的定位 tag——标记实体当前所在的游戏区域。值类型为 `TAG_ZONE` 枚举，包含：INVALID(0)、PLAY(1)、DECK(2)、HAND(3)、GRAVEYARD(4)、REMOVEDFROMGAME(5)、SETASIDE(6)、SECRET(7)。

客户端对 ZONE 有大量的读取和写入逻辑：

- **读取侧**：`EntityBase.GetZone()` 是全局通用的区域查询入口，几乎所有需要知道实体位置的地方都通过它（或直接 `GetTag(ZONE)`）查询。`GetZone()` 有特殊逻辑：先检查 `FAKE_ZONE`（用于动画/过渡中的"假"位置），找不到再 fallback 到 ZONE。
- **写入侧**：客户端在多个场景下 `SetTag(ZONE, ...)`——收到 HideEntity 网络消息时、早期投降处理时、ZoneMgr 预测 zone 变化时、HistoryManager 创建 fake 实体时、Entity 克隆时。
- **变更响应**：ZONE 的变化被 `HandleTagChange` 显式跳过——意味着 ZONE 变化不触发通用的 Entity UI 刷新，而是由 ZoneMgr 的专用 zone change 管线处理实体的实际移动（从 Card 到 Actor 的位置切换）。
- **实时通道**：ZONE 在实时 tag 初始化（`InitRealTimeValues`）和实时 tag 变更（`OnRealTimeTagChanged`）中都有专项处理——调用 `SetRealTimeZone()` 更新客户端侧即时镜像。

值的来源：由服务端通过 `Network.HistTagChange` 消息推送，客户端在多处同步写入。dbf 无静态记录——纯运行时 tag。

### 生命周期

- **写入**：服务端在实体创建/移动时设置 ZONE，通过 tag 变更消息下发。客户端在接收网络消息时同步写入，也在 ZoneMgr 预测和 HistoryManager fake entity 创建时写入。
- **读取**：全客户端范围——ZoneMgr、Actor、UI 各系统、Card 状态判断、Tooltip 面板等均依赖 ZONE 判断实体位置。
- **变化**：对局中频繁变化——实体在 DECK→HAND→PLAY→GRAVEYARD 之间流转，每次移动都伴随 ZONE 更新。
- **FAKE_ZONE 覆盖**：在动画过渡期间，`FAKE_ZONE` 可能暂时覆盖 ZONE 的返回值，使得 UI 在实体物理移动期间看到的是"目标区域"而非"当前区域"。

## 代码引用

按职责分组。

### GAME_TAG.cs — 枚举定义（行：587）
```csharp
ZONE = 49,
```

### TAG_ZONE.cs — 值枚举

```csharp
public enum TAG_ZONE
{
    INVALID,         // 0
    PLAY,            // 1
    DECK,            // 2
    HAND,            // 3
    GRAVEYARD,       // 4
    REMOVEDFROMGAME, // 5
    SETASIDE,        // 6
    SECRET           // 7
}
```

### 区域查询入口 — EntityBase.cs

**`GetZone()`（行：878-886）**
```csharp
public TAG_ZONE GetZone()
{
    TAG_ZONE tag = (TAG_ZONE)this.GetTag(GAME_TAG.FAKE_ZONE);
    if (tag != TAG_ZONE.INVALID)
    {
        return tag;
    }
    return (TAG_ZONE)this.GetTag(GAME_TAG.ZONE);
}
```

全局统一的区域查询方法。优先检查 FAKE_ZONE(1702)——实体在动画过渡期间可能有一个"假"位置（如从 HAND 移动到 PLAY 的途中，FAKE_ZONE=PLAY 而 ZONE 仍为 HAND），用于保证 UI 在动画期间看到正确的目标区域。

### 写入侧 — 网络消息处理

**Entity.cs — `OnHideEntity()`（行：59-68）**
```csharp
public void OnHideEntity(Network.HistHideEntity hideEntity)
{
    this.SetTagAndHandleChange<int>(GAME_TAG.ZONE, hideEntity.Zone);
    EntityDef entityDef = this.GetEntityDef();
    base.SetTag(GAME_TAG.ATK, entityDef.GetATK());
    base.SetTag(GAME_TAG.HEALTH, entityDef.GetHealth());
    base.SetTag(GAME_TAG.COST, entityDef.GetCost());
    base.SetTag(GAME_TAG.DAMAGE, 0);
    base.SetCardId(null);
}
```

收到 HideEntity 网络消息时，将实体 ZONE 设为消息指定的区域，同时重置 ATK/HEALTH/COST/DAMAGE。HideEntity 用于将实体从场上"隐藏"回定义状态。

**GameState.cs — `OnEarlyConcedeHideEntity()`（行：4320）**
```csharp
entity.SetTag(GAME_TAG.ZONE, hideEntity.Zone);
```

早期投降场景下处理 HideEntity，直接同步 ZONE。

**ZoneMgr.cs — `PredictZoneFromHideEntity()`（行：992-996）**
```csharp
private void PredictZoneFromHideEntity(ZoneMgr.TempZone tempZone, Network.HistHideEntity hideEntity)
{
    global::Entity tempEntity = this.RegisterTempEntity(hideEntity.Entity);
    this.PredictZoneByApplyingTag(tempZone, tempEntity, GAME_TAG.ZONE, hideEntity.Zone);
}
```

ZoneMgr 在预测 zone 变化时，将 HideEntity 中的 ZONE 信息应用到临时实体上。

**ZoneMgr.cs — `PredictZoneFromTagChange()`（行：999-1003）**
```csharp
private void PredictZoneFromTagChange(ZoneMgr.TempZone tempZone, Network.HistTagChange tagChange)
{
    global::Entity tempEntity = this.RegisterTempEntity(tagChange.Entity);
    this.PredictZoneByApplyingTag(tempZone, tempEntity, (GAME_TAG)tagChange.Tag, tagChange.Value);
}
```

同样的预测模式——将 tag 变更应用到临时实体以预测 zone 变化。当 tagChange.Tag == ZONE 时，这会更新临时实体的 ZONE 预测值。

### 变更响应 — Entity.cs

**`HandleTagChange()` 跳过 ZONE（行：796）**
```csharp
if (tag != GAME_TAG.ZONE)
{
    if (tag != GAME_TAG.CONTROLLER)
    {
        return;
    }
```

ZONE 的 tag 变更被 `HandleTagChange` 显式跳过——ZONE 变化不触发通用的 Entity UI 刷新，而是由 ZoneMgr 的专用 zone change 管线处理（从 Card 到 Actor 的位置切换、zone 过渡动画等）。

**实时通道 — `OnRealTimeTagChanged()`（行：155-157）**
```csharp
case GAME_TAG.ZONE:
    this.SetRealTimeZone(change.Value);
    return;
```

ZONE 通过实时通道（`OnRealTimeTagChanged`）更新时，调用 `SetRealTimeZone` 更新客户端侧即时镜像。

**实时通道 — `InitRealTimeValues()`（行：2855-2857）**
```csharp
case GAME_TAG.ZONE:
    this.SetRealTimeZone(tag.Value);
    continue;
```

对局初始化时的实时值列表中，ZONE 被专项处理。

### 名称判断 — Entity.cs

**`IsNameChange()`（行：1400-1415）**
```csharp
private bool IsNameChange(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.CARDTYPE)
    {
        if (tag - GAME_TAG.ZONE > 1 && tag != GAME_TAG.ENTITY_ID
            && tag != GAME_TAG.CARDTYPE)
        {
            return false;
        }
    }
    ...
    return true;
}
```

ZONE 的变化被视为"名称变更"的一部分——当实体的 ZONE 改变时（如进入手牌），可能需要更新显示的卡牌名称文本。

### 克隆/历史 — Entity.cs

**`CloneForZoneMgr()`（行：2618）**
```csharp
if (!base.IsHero())
{
    entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
}
```

为 ZoneMgr 克隆实体时，非英雄实体被预设到 HAND 区域。

### 历史/预览实体 — HistoryManager.cs

**创建预览实体（行：83）**
```csharp
entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
```

HistoryManager 创建历史/预览实体时（如对手打出的卡牌的预览），将其设为 HAND 区域。

### 调试输出 — Tags.cs（行：21-31）

```csharp
if (game_TAG != GAME_TAG.ZONE)
{
    goto IL_1DA;
}
```

调试输出时将 ZONE 的数值转换为 `TAG_ZONE` 枚举名（如 "PLAY"、"HAND"）。

### 其他消费场景（摘要）

以下文件通过 `GetTag(GAME_TAG.ZONE)` 或 `GetZone()` 查询实体区域，用于业务判断：

| 文件 | 行号 | 用途 |
|------|------|------|
| Actor.cs | 5718, 7150, 7167 | Actor 视觉更新——根据 ZONE 决定显示/隐藏、动画状态 |
| CutsceneCardLoader.cs | 295 | 过场动画卡片加载——过滤特定区域的实体 |
| EntityBase.cs | 885 | `GetZone()` 全局区域查询入口 |
| GameEntity.cs | 1523 | 游戏实体获取当前区域 |
| GameUtils.cs | 1536 | 工具方法——根据 ZONE 判断实体状态 |
| HistoryManager.cs | 103, 121, 145, 174 | 历史磁贴创建——根据 ZONE 决定历史条目类型 |
| KarazhanPortalSpell.cs | 86 | 卡拉赞传送门法术——根据实体区域决定特效行为 |
| PowerTaskList.cs | 1470 | Power 任务处理——根据 ZONE 判断任务是否可执行 |
| RewindGameSpellController.cs | 189, 324 | 倒带游戏——根据 ZONE 恢复实体状态 |
| SuperSpell.cs | 1448 | 超级法术——区域判断 |
| TeammateGameModeButtonViewer.cs | 322 | 队友视角按钮——根据区域决定显示 |
| TeammateHandViewer.cs | 73 | 队友手牌查看——根据区域过滤 |
| TeammateViewer.cs | 368 | 队友视角——根据区域更新 |
| TooltipPanelManager.cs | 1726 | 提示面板——根据区域决定提示内容 |
| ZoneMgr.cs | 1012, 1384, 1468, 1543, 1577 | Zone 管理器——多个位置读取 ZONE 判断和迁移实体 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FAKE_ZONE | 1702 | 覆盖 ZONE——在动画过渡期间，`GetZone()` 优先返回 FAKE_ZONE 的值，用于保证 UI 在动画期间看到目标区域 |
| ZONE_POSITION | 263 | 区域内的位置索引（如手牌中的第几张）——与 ZONE 配对使用，ZONE 决定"在哪个区域"，ZONE_POSITION 决定"在区域内的第几个" |
| CONTROLLER | 50 | `HandleTagChange` 中 ZONE 与 CONTROLLER 并列跳过默认处理。区域变更经常伴随控制权变更（如随从被"偷"到对方场上） |
| ENTITY_ID | 53 | `IsNameChange` 中 ZONE 与 ENTITY_ID 并列——两者变化都触发实体名称更新 |

## 值语义

**类型**：枚举（`TAG_ZONE`）

| 值 | 枚举名 | 含义 |
|----|--------|------|
| 0 | INVALID | 无效/未初始化 |
| 1 | PLAY | 战场上 |
| 2 | DECK | 牌库中 |
| 3 | HAND | 手牌中 |
| 4 | GRAVEYARD | 墓地 |
| 5 | REMOVEDFROMGAME | 已从游戏中移除（如被变形/放逐） |
| 6 | SETASIDE | 暂存区（如抉择卡牌暂存、奥秘触发前暂存） |
| 7 | SECRET | 奥秘区 |

## dbf 数据

dbf 无记录——纯运行时 tag，由服务端在实体创建和移动时设置。
