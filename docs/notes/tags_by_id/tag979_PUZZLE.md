# PUZZLE (979)

## 机制

标记一个实体为谜题（Puzzle）卡牌。`EntityBase.IsPuzzle()` 检查此 tag——仅当 `HasTag(PUZZLE) && !IsBaconSpell()` 同时满足时返回 true（Battlegrounds 酒馆法术即使有 PUZZLE tag 也不算谜题）。

消费端包括 `ActorNames`（actor 命名/显示逻辑中使用 `HasTag(PUZZLE)` 判断）以及其他调用 `IsPuzzle()` 的系统。

CARD_TAG 中 14 条记录，全部值为 1（布尔型）。

### 值的来源

来自 dbf 卡牌数据（静态定义）。

### 生命周期

随实体初始化时加载。对局期间不会变化。

## 代码引用

### EntityBase.cs — `IsPuzzle()`（行：640-643）

```csharp
public bool IsPuzzle()
{
    return this.HasTag(GAME_TAG.PUZZLE) && !this.IsBaconSpell();
}
```

### ActorNames.cs — 行：132-169（actor prefab 选择）

```csharp
bool flag7 = entityBase.HasTag(GAME_TAG.PUZZLE);
TAG_PUZZLE_TYPE puzzleType = entityBase.GetPuzzleType();
// ...
if (flag7)
{
    if (puzzleType == TAG_PUZZLE_TYPE.MIRROR) { return "Card_Play_Puzzle_Mirror.prefab:..."; }
    if (puzzleType == TAG_PUZZLE_TYPE.LETHAL) { return "Card_Play_Puzzle_Lethal.prefab:..."; }
    if (puzzleType == TAG_PUZZLE_TYPE.SURVIVAL) { return "Card_Play_Puzzle_Survival.prefab:..."; }
    if (puzzleType == TAG_PUZZLE_TYPE.CLEAR) { return "Card_Play_Puzzle_BoardClear.prefab:..."; }
}
```

根据 PUZZLE tag 和 puzzle 类型（MIRROR/LETHAL/SURVIVAL/CLEAR）选择对应的 actor prefab。

## 关联 tag

在 Assembly-CSharp 的 coordinator 指定的 2 个文件中搜索，客户端未找到其他 tag 的直接代码关联。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非谜题实体（默认） |
| 1 | 谜题实体（需同时满足非 Battlegrounds 酒馆法术才算 IsPuzzle=true） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | `IsPuzzle()` 的其他消费端——哪些系统依赖此判断改变行为 | 搜索范围限于 2 个代码文件 | 可能影响规则文本显示、交互逻辑等 |
| 2 | 14 张谜题卡牌的具体名称 | cardId 已知但未反查 dbf CARD 表 | 可通过 dbf CARD 表查询 |
