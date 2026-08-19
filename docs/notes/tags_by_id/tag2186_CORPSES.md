# CORPSES (2186)

## 机制

尸体计数器——死亡骑士职业的关键资源 tag，存储当前可用的尸体数量。随从死亡时增加尸体计数，使用尸体消耗型卡牌时减少计数。

### 客户端消费端

Player 类中通过 `GetNumCorpses()` 计算可用尸体数：

```csharp
int tag = base.GetTag(GAME_TAG.CORPSES);
int tag2 = base.GetTag(GAME_TAG.CORPSES_SPENT_THIS_GAME);
int num = tag - tag2;  // 可用尸体 = 总尸体 - 已消耗尸体
```

即 CORPSES 存储累计获得的尸体总数，CORPSES_SPENT_THIS_GAME (2639) 存储本局已消耗的尸体的数量，差值即为当前可用尸体数。

此外，在 Player 的 TagChange 处理中，当 CORPSES 或 CORPSES_SPENT_THIS_GAME 变更时，调用 `CorpseCounter.UpdateTextAll()` 刷新 UI 显示。

### 值的来源

纯运行时 tag——CARD_TAG 中无记录（0 条）。由服务端在随从死亡/尸体消耗时更新。

### 生命周期

- 对局开始：CORPSES = 0, CORPSES_SPENT_THIS_GAME = 0
- 随从死亡：服务端增加 CORPSES
- 使用尸体消耗卡牌：服务端增加 CORPSES_SPENT_THIS_GAME
- 客户端：GetNumCorpses() 计算差值，TagChange 时刷新 UI

## 代码引用

### GAME_TAG.cs — enum 定义（行 163）
```csharp
// Token: 0x040109F0 RID: 68080
CORPSES = 2186,
// Token: 0x040109F2 RID: 68082
CORPSES_SPENT_THIS_GAME = 2639,
```

### Player.cs — `GetNumCorpses()`（行 425-432）
```csharp
public int GetNumCorpses()
{
    if (this.GetHero() == null)
    {
        return 0;
    }
    int tag = base.GetTag(GAME_TAG.CORPSES);
    int tag2 = base.GetTag(GAME_TAG.CORPSES_SPENT_THIS_GAME);
    int num = tag - tag2;
    if (num >= 0)
    {
        return num;
    }
    return 0;
}
```
可用尸体 = 累计获得尸体数 - 本局已消耗尸体数。结果永不为负。

### Player.cs — TagChange 处理（行 1788-1791）
```csharp
if (tag == GAME_TAG.CORPSES || tag == GAME_TAG.CORPSES_SPENT_THIS_GAME)
{
    CorpseCounter.UpdateTextAll();
    return;
}
```
CORPSES 或 CORPSES_SPENT_THIS_GAME 变更时，立即刷新所有尸体计数器的 UI 显示。

### Player.cs — CORPSES 在 TagChange 复合 switch 中的位置（行 1673）
```csharp
// 在大量 tag 变更逻辑中，CORPSES 被识别但不做特殊处理
// CORPSES 的 UI 刷新由上面的具体分支处理
if (tag != GAME_TAG.CORPSES)
{
    if (tag - GAME_TAG.CURRENT_TEMP_SPELLPOWER_ARCANE > 8 ...
```
CORPSES 在复合 tag 变更处理链中被识别和过滤。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CORPSES_SPENT_THIS_GAME | 2639 | 本局已消耗尸体数——可用尸体 = CORPSES - CORPSES_SPENT_THIS_GAME |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无可用尸体 |
| N | 累计获得 N 个尸体（总计数，不含已消耗） |

实际可用尸体 = CORPSES - CORPSES_SPENT_THIS_GAME。CARD_TAG 中无记录（0 条）——纯运行时 tag。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | CORPSES 递增/CORPSES_SPENT_THIS_GAME 递增的具体服务端逻辑 | 客户端只读不写，无 SetTag 调用 | 推测服务端在随从死亡/使用尸体卡牌时更新 |
| 2 | CorpseCounter.UpdateTextAll() 的具体 UI 实现 | 未追踪此方法的实现 | CorpseCounter 类不在本次搜索范围内 |
