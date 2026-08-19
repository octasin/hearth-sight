# PUZZLE_TYPE (982)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 14 records (CARD_TAG 14) | `_query_card_tag.py` → 14 cards
> 🔵 客户端可验证 — GetTag 存在

## 机制

PUZZLE_TYPE 标记一张"谜题"（Puzzle）卡牌的谜题类型。在 EntityBase 中通过 `GetTag(GAME_TAG.PUZZLE_TYPE)` 读取，提供 `GetPuzzleType()` 方法返回 `TAG_PUZZLE_TYPE` 枚举值。

从客户端代码和 TAG_PUZZLE_TYPE 枚举可见，谜题分为四种类型：

| 枚举值 | TAG_PUZZLE_TYPE | 含义 |
|--------|-----------------|------|
| 0 | INVALID | 无效/非谜题 |
| 1 | MIRROR | 镜像谜题 |
| 2 | LETHAL | 斩杀谜题（最常见的类型，7 张卡牌） |
| 3 | SURVIVAL | 生存谜题 |
| 4 | CLEAR | 清场谜题 |

CARD_TAG 中 14 条记录的分布：LETHAL(7) > CLEAR(5) > MIRROR(1) > SURVIVAL(1)，说明斩杀和清场是谜题的主要类型。

### 值的来源

dbf 静态配置。CARD_TAG 中每个谜题卡牌配置了对应的 PUZZLE_TYPE 值。

### 生命周期

客户端通过 GetPuzzleType() 读取，用于在 UI 中判断谜题类型并展示对应的界面。写入方未在客户端代码中，推测由服务端从 dbf 配置加载。对局中值不会变化。

## 代码引用

### EntityBase.cs — `GetPuzzleType()`（行：556-559）

```csharp
// Token: 0x06013085 RID: 77957 RVA: 0x0011B259 File Offset: 0x00119459
public TAG_PUZZLE_TYPE GetPuzzleType()
{
    return (TAG_PUZZLE_TYPE)this.GetTag(GAME_TAG.PUZZLE_TYPE);
}
```

GetPuzzleType() 直接读取 PUZZLE_TYPE tag 并转换为 TAG_PUZZLE_TYPE 枚举，返回具体的谜题类型。与 GetCardType()（读取 CARDTYPE 返回 TAG_CARDTYPE）方法结构一致。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PUZZLE | 979 | 谜题系统主标记 tag，标记卡牌是否为谜题 |
| PUZZLE_PROGRESS | 980 | GAME_TAG.cs 中与 PUZZLE_TYPE 相邻，推测记录谜题进度 |
| PUZZLE_PROGRESS_TOTAL | 981 | GAME_TAG.cs 中与 PUZZLE_TYPE 相邻，推测记录谜题总步数 |
| PUZZLE_COMPLETED | 984 | GAME_TAG.cs 中与 PUZZLE_TYPE 相邻，标记谜题是否完成 |

## 值语义

**类型**：枚举（TAG_PUZZLE_TYPE）

| 值 | TAG_PUZZLE_TYPE | CARD_TAG 数量 |
|----|-----------------|--------------|
| 0 | INVALID | 0（非谜题或默认值） |
| 1 | MIRROR | 1 |
| 2 | LETHAL | 7 |
| 3 | SURVIVAL | 1 |
| 4 | CLEAR | 5 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 14 | 值分布：2(7) > 4(5) > 1(1) > 3(1)，均 isReferenceTag=0 |
