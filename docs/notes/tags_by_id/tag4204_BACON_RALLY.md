# BACON_RALLY (4204)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 146 records (CARD_TAG.json + KEYWORD_TEXT.json) | `_query_card_tag.py` → 145 cards
> 🔵 客户端可验证

## 机制

此 tag 是 Battlegrounds（酒馆战棋）中的 Rally 关键词。标记一张随从拥有 Rally 效果——满足特定条件时触发增益或特殊效果。

客户端在两个层面消费此 tag：
1. **分类查询**：`EntityBase.HasBaconRally()` 提供便捷方法，检查实体是否有此 tag。此方法在客户端多处被调用以判断是否需要展示 Rally 相关的 UI 提示或特效
2. **Tag 变更响应**：在 Card 的 tag 变更处理中，`BACON_RALLY` 的变化触发特殊处理流程，跳转到 tooltip 更新逻辑——当 Rally 状态变化时刷新卡牌的提示文本

写入方未在客户端代码中。Rally 的具体触发条件、效果和值计算均由服务端控制。客户端仅通过 HasTag 检查来驱动 UI 显示。

## 代码引用

### EntityBase.cs — `HasBaconRally()`（行：232）

```csharp
public bool HasBaconRally()
{
	return this.HasTag(GAME_TAG.BACON_RALLY);
}
```

便捷方法，与 `HasInspire()`、`HasOverKill()` 等关键词检查方法同模式。被客户端其他模块调用以判断是否需要展示 Rally 相关的视觉效果或 UI。

### Card.cs — Tag 变更处理（行：3433）

```csharp
if (tag == GAME_TAG.BACON_RALLY)
{
	goto IL_817;
}
```

当 `BACON_RALLY` 的 tag 值变化时，跳转到 tooltip 更新逻辑（标签 `IL_817`），刷新卡牌提示文本以反映 Rally 状态的变化。此代码路径确保 Rally 关键词的 tooltip 信息实时同步。

## 关联 tag

无明确关联 tag。Rally 作为独立的关键词，其触发条件和效果完全不依赖客户端可见的其他 tag。

## 值语义

**类型**：布尔（标记存在性）

| 值 | 含义 |
|----|------|
| 不存在或 0 | 无 Rally 效果 |
| 1 | 拥有 Rally 关键词 |

dbf 中 145 张卡的值均为 1。

## dbf

共 146 条记录：
- CARD_TAG.json：145 条（145 张不同卡牌，值均为 1）。其中 122 条同时标记了 `isPowerKeywordTag`，25 条标记了 `isReferenceTag`
- KEYWORD_TEXT.json：1 条（m_ID=360），关键词名 `GLOBAL_KEYWORD_BACON_RALLY`，注释名 "Rally"
