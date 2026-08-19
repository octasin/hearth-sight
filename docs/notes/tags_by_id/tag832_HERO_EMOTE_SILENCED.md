# HERO_EMOTE_SILENCED (832)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，HERO_EMOTE_SILENCED（英雄沉默时表情）可能控制英雄受到沉默效果时是否允许使用表情（emote）。客户端代码中未找到 HasTag/GetTag/SetTag 调用，写入和核心行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1349）
```csharp
HERO_EMOTE_SILENCED = 832,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SILENCE | 339 | 推测关联——HERO_EMOTE_SILENCED 是沉默的子类型，专门控制英雄被沉默时的表情行为 |
