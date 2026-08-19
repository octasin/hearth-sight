# FINALE (2820)

## 机制

FINALE 是"终曲"关键字 tag。根据游戏字符串定义：**"A bonus if this spends all your remaining Mana"**（消耗你所有剩余法力值时触发额外效果）。

此 tag 在 dbf 中有 25 条记录，23 条为 `isPowerKeywordTag`（强力关键字），全部值为 1。这意味着有 25 张卡牌带有"终曲"关键字，其中 23 张将此关键字标记为强力关键字。

此 tag 是静态关键字标记 tag。tag 本身声明"此卡牌有终曲关键字"，不执行终曲的实际游戏逻辑。触发条件判断（是否消耗了所有剩余法力值）和 bonus 效果的执行由服务端 power 脚本处理。

终曲关键字首次出现在"巫妖王的进军"（March of the Lich King）扩展中，是死亡骑士职业和部分中立卡牌的关键字机制。（**此归属信息来自社区知识，非客户端代码验证**）

### 值的来源

dbf 静态数据。25 张卡牌在 `CARD_TAG` 表中预设 `FINALE = 1`，其中 23 张同时标记 `isPowerKeywordTag = 1`。

### 生命周期

对局前由 dbf 载入，对局中不变。此 tag 是静态关键字标记。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。此 tag 仅在枚举中出现：

### GAME_TAG.cs — 枚举定义（行：1671）

```csharp
// Token: 0x04010CB9 RID: 68793
FINALE = 2820,
// Token: 0x04010CBA RID: 68794
OVERHEAL,
```

**注意**：客户端代码中出现了 `ScenarioDbId.ICC_08_FINALE`（GameMgr.cs 行 2881），这是冰冠堡垒第八区的场景 ID，与 FINALE tag 无关——仅名称巧合。

### 游戏字符串定义

来源：`Strings/enUS/GLOBAL.txt`

```
GLOBAL_KEYWORD_FINALE	Finale
GLOBAL_KEYWORD_FINALE_TEXT	A bonus if this spends all your remaining Mana.
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERHEAL | 2821 | 枚举中相邻 ID（2820/2821），同为较新的关键字机制。此关联仅基于 ID 相邻——两个关键字的游戏机制（终曲 vs 过量治疗）无直接关系 |

## 值语义

**类型**：布尔（关键字 tag——标记"有/无此关键字"）
**CARD_TAG 记录数**：25 条（脚本查询确认，全部值=1，23 条 isPowerKeywordTag=1）

| 值 | 含义 |
|----|------|
| 0 或缺失 | 无终曲关键字 |
| 1 | 此卡牌有终曲关键字（通常为强力关键字） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 终曲的触发条件判断逻辑（如何判断"消耗了所有剩余法力值"） | 服务端 power 脚本中实现 | 字符串定义明确说明了机制方向 |
| 2 | 25 条记录中有 2 条非 isPowerKeywordTag 的具体含义 | 数据可查但未逐条分析 | 值与其余记录一致（=1），差异仅在属性标记 |
