# ECHO (846)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 41 records (CARD_TAG + KEYWORD_TEXT + SUBSET_RULE) | `_query_card_tag.py` → 34 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

ECHO（回响）是"The Witchwood"扩展引入的关键词。具有 ECHO 的卡牌在被打出后，会在手牌中生成一张幽灵复制（ghost copy），该复制在回合结束时消失。如果在同一回合中继续打出复制的 ECHO 卡牌，会再次生成新的复制，以此类推——只要法力足够，同一张卡牌可以在同一回合内反复打出。

客户端代码中，ECHO 仅有 `EntityBase.HasTag(ECHO)`（推测通过 EntityBase 继承链间接调用，实际的 HasTag 调用位于 `GIL_Dungeon_Boss_50h.cs`）用于 PvE Boss 的语音触发。核心的幽灵复制生成逻辑（复制卡牌、回合结束清除）由服务端 power 脚本控制，客户端不可得。`EntityBase` 中没有显式的 `HasEcho()` 方法——它通过通用的 HasTag 接口查询。

34 张卡牌在 CARD_TAG 中携带此 tag：28 张值=1（具有回响），6 张值=0（明确标记不具有回响或作为引用）。23 条为 isPowerKeywordTag（作为关键词显示）。

## 代码引用

### GIL_Dungeon_Boss_50h.cs — Boss 语音触发（行：94-97）
```csharp
if (entity.HasTag(GAME_TAG.ECHO))
{
    yield return base.PlayLineOnlyOnce(enemyActor, "VO_GILA_BOSS_50h_Male_Spirit_EventPlaysEcho_04.prefab:ee8e8af8894c43c478c0a5c2841b8a0d", 2.5f);
}
```
The Witchwood 地下城 Boss（GILA_BOSS_50h，Spirit）的脚本：当对手打出具有 ECHO 的卡牌时，Boss 播放特定的回响相关语音。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 34 | 28 张值=1（具有回响），6 张值=0；3 条 isReferenceTag=1，23 条 isPowerKeywordTag=1 |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_ECHO`，tooltip 排序 45000 |
| SUBSET_RULE | 6 | 多个子集的过滤规则（ECHO=0 的排除规则 和 ECHO=1 的包含规则） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|------|---------|
| GHOSTLY | 785 | 回响机制生成的临时复制标记为 GHOSTLY——回合结束时被清除 |
| TWINSPELL | 1193 | 类似"一次打出、生成复制"的关键词——但 TWINSPELL 只生成一次且复制不消失 |

## 值语义

**类型**：布尔（标记）

| 值 | 含义 |
|----|------|
| 0 | 不具有 ECHO（或明确禁用） |
| 1 | 具有 ECHO——打出后在手牌生成幽灵复制，回合结束时消失 |

服务端负责幽灵复制的生成和清除逻辑，客户端不可得。
