# JUST_PLAYED (261)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

JUST_PLAYED 是一个运行时布尔标记，表示实体"刚刚被打出"。在 HistoryManager 中，通过 `!HasTag(GAME_TAG.JUST_PLAYED)` 检查——如果实体不带此 tag，则标记 flag 为 true。推测服务端在卡牌被打出时临时写入此 tag，客户端用它来判断是否需要在历史记录中特殊处理（如防止重复记录同一实体的"被打出"事件）。

dbf 无记录，说明此 tag 为纯运行时 tag——不由卡牌静态数据配置，仅在卡牌被打出的瞬间由服务端写入。

### 值的来源

运行时由服务端写入（推测在卡牌从手牌被打出时设置，处理完毕后可能被清除）。客户端仅读取（HasTag），不写入。

### 生命周期

推测生命周期极为短暂——卡牌被打出瞬间设置，用于历史记录判定。具体写入时机和清除逻辑无法从客户端代码确认。

## 代码引用

### HistoryManager.cs — flag 判定（行：1065）

```csharp
if (originalEntity != null && !originalEntity.HasTag(GAME_TAG.JUST_PLAYED))
{
    flag = true;
}
```

在历史管理器中使用。如果原始实体存在且不带 JUST_PLAYED tag，则设置 flag 为 true——用于判断该实体是否需要特殊的历史记录处理。结合上下文（前面检查 IS_USING_PREPARE_OPTION，后面检查 COLOSSAL），此处的 flag 控制历史记录的显示方式。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IS_USING_PREPARE_OPTION | - | HistoryManager 中同一代码块的上一个检查条件 |
| COLOSSAL | - | HistoryManager 中同一代码块的下一个检查条件 |
| FROZEN | 260 | GAME_TAG.cs 中相邻枚举值（FROZEN=260, JUST_PLAYED=261） |

## 值语义

**类型**：推测为布尔型（从 HasTag 使用方式推断——只检查"有/无"）

值语义无法从客户端代码完全确定（仅有 HasTag 检查，无值读取或赋值操作）。
