# ANOMALY2 (3183)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储当前对局中**第二个异常规则（Anomaly）**的卡牌 DBID。与 `ANOMALY1`（3182）对称——每局游戏可能激活 1-2 个异常规则，此 tag 对应第二个槽位。

客户端在两处读取此 tag 的值，读取方式与 `ANOMALY1` 完全一致：

1. **异常徽章 UI**（`AnomalyMedallion.InitializeAnomalyUI()`）：获取 GameEntity 上的 anomaly ID 列表，用于显示对局中当前激活的异常规则徽章。
2. **换牌阶段**（`MulliganManager.GetAnomalies()`）：获取 anomaly ID 列表，用于判断当前对局是否有启用的异常规则。

两处代码分别在读取 `ANOMALY1` 之后紧接着读取 `ANOMALY2`，非零值加入 anomaly ID 列表。值为 0 表示该槽位无异常规则。

此 tag 存储在 GameEntity 上。异常规则的具体逻辑未在客户端代码中暴露（推测由服务端控制或配置表定义）。值的来源、设置时机（推测在对局开始时）在客户端代码中不可见。

### 值的来源

值由服务端设置到 GameEntity 上。dbf 中无直接记录——`ANOMALY2` 本身是 tag 存储槽位，其值指向 dbf 中的 anomaly 卡牌 ID。写入方未在客户端代码中。

### 生命周期

客户端在对局初始化阶段读取（`InitializeAnomalyUI()`）和换牌阶段读取（`GetAnomalies()`）。tag 值在对局中是否会被修改无法从客户端确认。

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

从 GameEntity 读取 `ANOMALY1` 和 `ANOMALY2`，非零值加入列表并渲染异常徽章 UI。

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

换牌阶段查询对局的异常规则列表。调用方 `IsHearthstoneAnomaliesActive()` 用 `Count > 0` 判断是否有激活的异常。

### GAME_TAG.cs — 枚举定义（行：97）

```csharp
ANOMALY2,
```

（紧随 ANOMALY1=3182，C# 枚举中隐式赋值为 3183。）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ANOMALY1 | 3182 | 对称的第一个异常槽位，所有读取方同时读取两者 |
| BACON_GLOBAL_ANOMALY_DBID | 2897 | 同样位于 MulliganManager 附近，另一个 anomaly 相关 tag |

## 值语义

**类型**：数值（卡牌 DBID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无异常规则激活（对应槽位为空） |
| >0 | 卡牌 DBID，指向 dbf 中定义的异常规则卡牌 |
