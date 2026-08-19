> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_3 (1330)

## 机制

这是一个纯调试 tag，用于开发时在屏幕上显示 Smart Discover 系统的被动评估结果。从名称推断，此 tag 存储的是第三个被动效果评估结果对应的实体 ID。

客户端代码中，`SmartDiscoverDebugManager.GetStringForPassiveResults()` 通过 `player.GetTag()` 读取此 tag 的值，将其作为实体 ID 传给 `DefLoader.GetEntityDef()` 来获取对应卡牌的名称，最终格式化为调试文本显示在屏幕上。

此 tag 是连续的三元组之一（RESULT_1 = 1328, RESULT_2 = 1329, RESULT_3 = 1330），共同展示 Smart Discover 被动评估的三条结果。

### 值的来源

值的来源和写入方未在客户端代码中——客户端仅读取。推测由服务端在调试模式下设置到 Player 实体上。dbf 中无此 tag 的记录（纯运行时 tag）。

### 生命周期

仅在调试/开发模式下有意义。客户端通过 `GetTag()` 读取后立即使用，不做持久化。写入方由服务端控制，客户端未暴露。

## 代码引用

### SmartDiscoverDebugManager.cs — `GetStringForPassiveResults()`（行：253）
```csharp
int tag = player.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_1);
if (tag == 0)
{
    return "";
}
EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
string text = "Unknown";
if (entityDef != null)
{
    text = entityDef.GetName();
}
tag = player.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_2);
entityDef = DefLoader.Get().GetEntityDef(tag, true);
string text2 = "Unknown";
if (entityDef != null)
{
    text2 = entityDef.GetName();
}
tag = player.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_3);
entityDef = DefLoader.Get().GetEntityDef(tag, true);
string text3 = "Unknown";
if (entityDef != null)
{
    text3 = entityDef.GetName();
}
return string.Format("Passive Results for {0}:\n1. {1}\n2. {2}\n3. {3}", new object[]
{
    player.GetName(),
    text,
    text2,
    text3
});
```
从 Player 实体读取 tag 值，将其作为实体 ID 解析卡牌名称，用于调试文本显示。如果 RESULT_1 为 0，则整个函数提前返回空串。三个结果 tag 依次读取，RESULT_3 是最后一个——值被用作 `GetEntityDef()` 的 cardId 参数来获取第三个被动评估结果的名称。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_1 | 1328 | 同一函数中连续读取的三元组，分别存储第一/第二/第三个被动评估结果 |
| SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_2 | 1329 | 同上，第二个结果 |

## 值语义

**类型**：数值（实体 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无结果（或结果不存在） |
| N (>0) | 指向某个实体定义的 cardId，其名称用于调试显示 |

值语义基于代码行为推断——tag 值被直接传给 `GetEntityDef(tag, true)`，因此值应为有效的 cardId。
