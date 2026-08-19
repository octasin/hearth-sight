# ANOMALY1 (3182)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储当前对局中**第一个异常规则（Anomaly）**的卡牌 DBID。Anomaly 是炉石的一种对局变体规则——每局游戏可能激活 1-2 个异常规则，改变正常对局逻辑。`ANOMALY1` 对应第一个异常槽位，`ANOMALY2`（3183，从枚举定义推断——GAME_TAG.cs 中 ANOMALY2 紧随 ANOMALY1=3182 且无显式值）对应第二个。

客户端在两处读取此 tag 的值：

1. **异常徽章 UI**（`AnomalyMedallion.InitializeAnomalyUI()`）：获取 GameEntity 上的 anomaly ID 列表，用于显示对局中当前激活的异常规则徽章（Medallion）。`InitializeAnomalyUI(list, true)` 的第二个参数 `true` 的作用未在客户端代码中暴露。
2. **换牌阶段**（`MulliganManager.GetAnomalies()`）：获取 anomaly ID 列表，用于判断当前对局是否有启用的异常规则——如有，换牌界面需要展示异常信息。

两处代码结构完全一致：分别读取 `ANOMALY1` 和 `ANOMALY2` 的 tag 值，如果值为非零则加入列表。值为 0 表示该槽位无异常规则。

此 tag 存储在 GameEntity 上——GameEntity 是全局对局实体，承载对局级别的配置数据。异常规则的具体逻辑、各 anomaly ID 对应的规则效果未在客户端代码中暴露（推测由服务端控制或配置表定义）。

### 值的来源

值由服务端设置到 GameEntity 上。dbf 中无直接记录——`ANOMALY1` 本身是 tag 存储槽位，其值指向另一个 dbf 表中的 anomaly 卡牌 ID。具体设置的时机（推测在对局开始时）在客户端代码中不可见。

### 生命周期

客户端在对局初始化阶段读取（`InitializeAnomalyUI()`，AnomalyMedallion 初始化时调用一次）和换牌阶段读取（`GetAnomalies()`）。tag 值在对局中是否会被修改无法从客户端确认——两处读取代码不能证明"整个对局中不会改变"。

## 代码引用

### AnomalyMedallion.cs — `InitializeAnomalyUI()`（行：102-129）

```csharp
private void InitializeAnomalyUI()
{
    if (this.m_initialized)
    {
        return;
    }
    GameState gameState = GameState.Get();
    if (gameState == null)
    {
        return;
    }
    GameEntity gameEntity = gameState.GetGameEntity();
    if (gameEntity == null)
    {
        return;
    }
    List<int> list = new List<int>();
    int tag = gameEntity.GetTag(GAME_TAG.ANOMALY1);
    if (tag != 0)
    {
        list.Add(tag);
    }
    int tag2 = gameEntity.GetTag(GAME_TAG.ANOMALY2);
    if (tag2 != 0)
    {
        list.Add(tag2);
    }
    this.InitializeAnomalyUI(list, true);
}
```

从 GameEntity 读取 `ANOMALY1` 和 `ANOMALY2` 的值，非零值加入 anomaly ID 列表，传递给 `InitializeAnomalyUI(list, true)` 渲染异常徽章 UI。0 值表示该槽位无异常。

### MulliganManager.cs — `GetAnomalies()`（行：4011-4024）

```csharp
private List<int> GetAnomalies()
{
    List<int> list = new List<int>();
    GameEntity gameEntity = GameState.Get().GetGameEntity();
    int tag = gameEntity.GetTag(GAME_TAG.ANOMALY1);
    if (tag != 0)
    {
        list.Add(tag);
    }
    tag = gameEntity.GetTag(GAME_TAG.ANOMALY2);
    if (tag != 0)
    {
        list.Add(tag);
    }
    return list;
}
```

换牌阶段查询当前对局的异常规则列表。获取方式与 `AnomalyMedallion` 中完全一致——从 GameEntity 读取两个 anomaly tag，非零值加入列表。调用方 `IsHearthstoneAnomaliesActive()` 用 `Count > 0` 判断是否有激活的异常。

### GAME_TAG.cs — 枚举定义（行：95-97）

```csharp
ANOMALY1 = 3182,
// Token: 0x040109A6 RID: 68006
ANOMALY2,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ANOMALY2 | 3183 | 对称的第二个异常槽位，所有读取方同时读取两者。3183 为从枚举定义推断的值 |
| BACON_GLOBAL_ANOMALY_DBID | 2897 | 同样位于 MulliganManager 中，另一个 anomaly 相关 tag，存储全局异常 DBID |

## 值语义

**类型**：数值（卡牌 DBID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无异常规则激活（对应槽位为空） |
| >0 | 卡牌 DBID，指向 dbf 中定义的异常规则卡牌 |
