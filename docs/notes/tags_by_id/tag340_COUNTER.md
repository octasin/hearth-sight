# COUNTER (340)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site | 🔵 客户端可验证
> `_query_dbf_tag.py` → 18 条记录 (CARD_TAG 17 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 17 cards

## 机制

COUNTER 是"反制"关键词标记。带有此 tag 的随从会反制（抵消）敌方下一个法术——法术被施放后无效化，COUNTER 效果随之消耗。这是炉石中经典的关键词机制：随从在场时充当一次性的法术屏障。

客户端通过 EntityBase 的 `HasCounter()` 方法读取此 tag——简单的 `HasTag(GAME_TAG.COUNTER)` 布尔检查。与相邻的 `HasHonorableKill()` 等方法模式一致，属于 EntityBase 上的关键词能力判断方法。

KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Counter"、`m_name` 为 `GLOBAL_KEYWORD_COUNTER`，确认此 tag 对应游戏内"反制"关键词文本。CARD_TAG 中 17 条记录（16 条 isReferenceTag + 1 条 isPowerKeywordTag），值均为 1——表明这是布尔型标记。

### 值的来源

dbf 静态配置（CARD_TAG 中有 17 条记录）或运行时赋予。那 1 条 `isPowerKeywordTag: 1` 的记录暗示此 tag 也可能由 Power 脚本在运行时动态设置。写入方未完全在客户端代码中——推测服务端和 dbf 配置共同管理。

### 生命周期

推测随从进场时从 CARD_TAG 加载（如果静态配置）。当反制触发（敌方施放法术被抵消）后，推测服务端清除此 tag（消耗一次性效果）。客户端代码仅展示读取侧（HasTag），写入/清除逻辑由服务端控制。

## 代码引用

### EntityBase.cs — `HasCounter()`（行：260-263）

```csharp
public bool HasCounter()
{
    return this.HasTag(GAME_TAG.COUNTER);
}
```

EntityBase 上的标准关键词判断方法。与同类的 `HasHonorableKill()`（行 254-257）、`IsImmune()`（行 266-269）等方法模式一致——通过 HasTag 检查单个 tag 是否存在。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMUNE | 326 | EntityBase 中 `IsImmune()` 与 `HasCounter()` 相邻，两者均为防御性关键词 |
| HONORABLE_KILL | — | EntityBase 中相邻的关键词判断方法，同属 EntityBase 能力检查系列 |

## 值语义

**类型**：布尔（HasTag 检测）

| 值 | 含义 |
|----|------|
| 0 / 无此 tag | 无反制效果 |
| 1 / 有此 tag | 反制下一个敌方法术（推测触发后清除） |
