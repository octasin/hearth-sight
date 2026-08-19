# RESOURCES_USED (25)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 5 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

记录玩家当前回合已消耗的法力水晶数量。挂载在 Player 实体上，值为整数（0 到当前法力水晶上限）。

主要消费场景在 `ManaCrystalMgr.UpdatePermanentCrystalStates()` 中：遍历永久水晶列表，前 N 个（N=RESOURCES_USED）设置为 USED 状态（灰色/消耗态），剩余水晶设置为 READY（可用态）。这是驱动法力水晶 UI 动画的核心数据——每消耗一点法力，RESOURCES_USED 递增，对应的水晶从蓝色变为灰色。

与 `RESOURCES`（当前可用法力，tagId=316）和 `OVERLOAD_OWED`（过载锁定数量，tagId=216）共同构成法力消耗计算链：
- `RESOURCES` = 总水晶 - 已消耗
- `RESOURCES_USED` = 已消耗数量
- `OVERLOAD_OWED` = 下回合将被锁定的数量（视觉上用锁图标标记）

### 值的来源

服务端在每次消耗法力后更新。客户端代码中未找到 SetTag 调用。

### 生命周期

每回合重置（回合开始时归零），随法力消耗递增。每次 `UpdatePermanentCrystalStates()` 被调用时（法力变化、水晶动画完成等事件触发）读取当前值。

## 代码引用

### ManaCrystalMgr.cs — 水晶状态更新（行：626-636）
```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.RESOURCES_USED);
int tag2 = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.OVERLOAD_OWED);
int num = 0;
while (num < tag && num != this.m_permanentCrystals.Count)
{
	if (this.m_permanentCrystals[num].state != ManaCrystal.State.USED)
	{
		this.m_permanentCrystals[num].state = ManaCrystal.State.USED;
	}
	num++;
}
```
核心视觉更新逻辑：根据 RESOURCES_USED 值，将前 N 个水晶设为 USED 状态（灰色），触发动画过渡。

### Player.cs — 对手 tag 变更监听（行：1754）
```csharp
if (tag != GAME_TAG.RESOURCES)
{
```
在 `OnOpposingPlayerTagChanged` 中，RESOURCES 变化也在同一判断链中，表明法力相关 tag 在同一 handler 中处理。

### Player.cs — 多处读取（行：409, 1118, 1487, 2094）
```csharp
// 典型使用模式：
player.GetTag(GAME_TAG.RESOURCES_USED)
```
Player 中多处读取此 tag 用于法力消耗验证、UI 显示逻辑和 combo 判断。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RESOURCES | 26 | 同一法力系统——当前可用法力（= 总水晶 - USED） |
| OVERLOAD_OWED | 296 | 同一水晶状态更新时间步——过载锁定数量在相邻代码中读取 |
| NUM_TURNS_LEFT | 272 | 同一 OnOpposingPlayerTagChanged 判断链——相邻的分支处理 |

## 值语义

**类型**：整数（已消耗水晶数）

| 值 | 含义 |
|----|------|
| 0 | 本回合尚未消耗任何法力 |
| N | 已消耗 N 点法力。前 N 个水晶显示为 USED（灰色），N+1 以后显示为 READY（蓝色） |
