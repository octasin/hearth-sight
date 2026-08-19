# ZONE_POSITION (263)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 17 files, 30 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

ZONE_POSITION 表示实体在其当前所在 Zone 中的位置索引，值为从 1 开始的整数。典型场景：手牌中第几张、随从区第几个位置、奥秘区第几个槽位。ZONE_POSITION 与 ZONE (264) 协作决定实体在游戏中的空间位置——ZONE 决定"哪个区域"，ZONE_POSITION 决定"区域内第几个"。

### 值的来源

值由服务端在实体进入 Zone 时设定。客户端代码中，ZONE_POSITION 可在以下场景被 SetTag 写入：
- 队友观战（TeammateViewer）：从队友数据中获取 `entityData.ZonePos` 并设定
- RewindGameSpellController：时光回溯法术执行时，从历史数据恢复实体的 ZONE、ZONE_POSITION、CONTROLLER
- ZoneMgr 实体注册：临时实体（`RegisterTempEntity`）继承标签时复制 ZONE_POSITION

### 生命周期

ZONE_POSITION 在实体 Zone 变更时由服务端更新。客户端通过 `OnRealTimeTagChanged` 监听变化：当 ZONE_POSITION 改变时，调用 `SetRealTimeZonePosition()` 存储新值，随后通知 `ZoneMgr.Get().OnRealTimeZonePosChange(this)` 更新 UI 布局。

读取路径有层叠 fallback：`GetZonePosition()` 先检查 `FAKE_ZONE_POSITION`（客户端覆盖值，用于动画过渡等），若 > 0 则返回；否则返回 ZONE_POSITION 的真实值。

## 代码引用

### 核心：实体层

#### Entity.cs — `OnRealTimeTagChanged()`（行：201-207）

```csharp
if (tag != GAME_TAG.ZONE_POSITION)
{
    return;
}
this.SetRealTimeZonePosition(change.Value);
ZoneMgr.Get().OnRealTimeZonePosChange(this);
return;
```

ZONE_POSITION 实时变更的处理入口：存储值 + 通知 ZoneMgr 更新布局。与 CONTROLLER、ZONE、DIVINE_SHIELD 等同属实时 tag 变更处理链。

#### Entity.cs — 批量 tag 初始加载（行：2889-2892）

```csharp
if (name == GAME_TAG.ZONE_POSITION)
{
    this.SetRealTimeZonePosition(tag.Value);
    continue;
}
```

实体初始化时，从网络数据批量加载 tag 列表，ZONE_POSITION 在其中被单独处理（调用实时变更方法而非标准 SetTag）。

#### EntityBase.cs — `GetZonePosition()`（行：889-897）

```csharp
public int GetZonePosition()
{
    int tag = this.GetTag(GAME_TAG.FAKE_ZONE_POSITION);
    if (tag > 0)
    {
        return tag;
    }
    return this.GetTag(GAME_TAG.ZONE_POSITION);
}
```

读取实体的区位置：优先使用 FAKE_ZONE_POSITION（客户端动画覆盖值），仅当 FAKE_ZONE_POSITION <= 0 时才使用 ZONE_POSITION 真实值。这是所有 UI 布局组件读取位置的标准入口。

#### Entity.cs — tag 过滤（行：1410）

```csharp
else if (tag != GAME_TAG.ZONE_POSITION && tag != GAME_TAG.OVERRIDECARDNAME && tag != GAME_TAG.CARD_NAME_DATA_1)
{
    return false;
}
return true;
```

ZONE_POSITION 属于需要保留处理的 tag 之一——在 tag 变更过滤逻辑中，ZONE_POSITION、OVERRIDECARDNAME、CARD_NAME_DATA_1 被标记为需要继续处理的 tag。

### 核心：ZoneMgr

#### ZoneMgr.cs — zone 变更检测（行：1382-1394, 1466-1478, 1575-1583）

```csharp
// 示例（三处逻辑相同，仅上下文不同）
if (name <= GAME_TAG.ZONE_POSITION)
{
    if (name != GAME_TAG.ZONE)
    {
        if (name == GAME_TAG.CONTROLLER)
        {
            goto IL_BF;
        }
        if (name != GAME_TAG.ZONE_POSITION)
        {
            continue;
        }
        goto IL_BA;
    }
}
```

ZoneMgr 在三处遍历实体 tag 列表（zone change 构建、实体注册、网络实体处理），每处都检查 ZONE_POSITION 是否为变更 tag 之一。若 ZONE_POSITION 变更，跳转到 IL_BA（zone 变更标记处理）。三处代码逻辑完全一致——ZONE_POSITION 与 ZONE、CONTROLLER、FAKE_ZONE、FAKE_ZONE_POSITION、FAKE_CONTROLLER 并列为核心 zone 变更 tag。

### RewindGameSpellController — 时光回溯

#### RewindGameSpellController.cs — 优先 tag 列表（行：185-190）

```csharp
private List<GAME_TAG> GetPriorityTagsList()
{
    List<GAME_TAG> list = new List<GAME_TAG>
    {
        GAME_TAG.ZONE,
        GAME_TAG.ZONE_POSITION,
        GAME_TAG.DAMAGE,
        ...
```

ZONE_POSITION 排在 RewindGameSpellController 优先 tag 列表的第二位（仅次于 ZONE）。时光回溯法术按此顺序依次恢复实体的历史 tag 值。

#### RewindGameSpellController.cs — 历史恢复（行：324-328）

```csharp
if (tag2 != null)
{
    entity.SetTag(GAME_TAG.ZONE, tag2.Value);
}
if (tag3 != null)
{
    entity.SetTag(GAME_TAG.ZONE_POSITION, tag3.Value);
}
```

时光回溯执行时，从历史数据获取实体的 zone/zone_position/controller，按序 SetTag 恢复。恢复后 card 通过 `SetTransitionStyle(ZoneTransitionStyle.INSTANT)` 执行即时过渡动画。

### 队友观战

#### TeammateViewer.cs — 实体构建（行：373-375）

```csharp
if (entityData.HasZonePos)
{
    entity.SetTag(GAME_TAG.ZONE_POSITION, entityData.ZonePos);
}
```

队友观战模式中，从队友数据构造实体时写入 ZONE_POSITION。仅在队友数据明确包含 `HasZonePos` 时设定。

#### TeammateMinionViewer.cs — 随从区布局（行：143-145）

```csharp
if (entity.HasTag(GAME_TAG.ZONE_POSITION))
{
    index = entity.GetTag(GAME_TAG.ZONE_POSITION) - (flag ? 1 : this.m_opposingMinionsZonePosOffset);
}
```

队友随从查看器中，根据 ZONE_POSITION 计算随从在场景中的物理位置。敌我双方使用不同的偏移量计算卡片坐标。

### PvE Boss 场景

以下 PvE 场景文件在 boss 战逻辑中 HasTag/GetTag ZONE_POSITION，用于判断实体位置和触发特定阶段效果（如"第 N 个位置的随从死亡"等）。所有场景均使用 `HasTag(ZONE_POSITION)` 检测 + `GetTag(ZONE_POSITION)` 读取值的模式：

| 文件 | 行号 | 用途 |
|------|------|------|
| BoH_Anduin_06.cs | 285 | 安度因之书第 6 章 |
| BoH_Anduin_08.cs | 383 | 安度因之书第 8 章 |
| BoH_Rexxar_03.cs | 272 | 雷克萨之书第 3 章 |
| BoH_Thrall_02.cs | 305 | 萨尔之书第 2 章 |
| BoH_Valeera_01.cs | 261 | 瓦莉拉之书第 1 章 |
| BTA_Prologue_Fight_02.cs | 282 | 恶魔猎手续章第 2 战 |
| LettuceMissionEntity.cs | 1522, 1536 | 佣兵任务实体 |
| LettucePvEMissionEntity.cs | 117-118 | 佣兵 PvE 任务实体 |
| LettuceTutorialBossMissionEntity.cs | 120 | 佣兵教程 Boss |
| TB_BaconShop_Tutorial.cs | 1154 | 酒馆战棋教程 |

## dbf 数据

无 dbf 记录——ZONE_POSITION 是纯运行时 tag，值由服务端在对局中动态设置，不存储在卡牌静态数据中。

## 值语义

**类型**：整数（从 1 开始）。区位置索引。

值的含义取决于 ZONE 的值：
- ZONE=PLAY 时：随从区从左到右的位置（1 = 最左侧）
- ZONE=HAND 时：手牌中的位置
- ZONE=SECRET 时：奥秘区的位置
- ZONE=DECK 时：牌库中的位置

值为 0 通常表示未设定或无效位置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZONE | 264 | 与 ZONE_POSITION 联合决定实体完整位置——ZONE 决定区域类型，ZONE_POSITION 决定区域内索引 |
| FAKE_ZONE_POSITION | 不详 | 客户端覆盖值——GetZonePosition() 优先读取，用于动画过渡和视觉布局，>0 时覆盖 ZONE_POSITION |
| FAKE_ZONE | 不详 | 同属 ZoneMgr zone 变更检测组——客户端 zone 覆盖值 |
| CONTROLLER | 48 | 同属 ZoneMgr zone 变更检测组——实体控制者 |
