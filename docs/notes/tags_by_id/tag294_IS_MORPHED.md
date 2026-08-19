# IS_MORPHED (294)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，IS_MORPHED 是一个状态标记，推测表示一个实体已经经过了变形（morph）操作。客户端代码中未找到此 tag 的消费逻辑，CARD_TAG.json 中无记录，dbf 中也无记录。

需要诚实说明：由于三无（无客户端消费代码、无 dbf 记录），无法确认此 tag 是否在实际游戏中被使用。它可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。客户端无法验证。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：975）
```csharp
IS_MORPHED = 294,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MORPH | 293 | 推测：从名称推断，MORPH 标记卡牌能力，IS_MORPHED 标记实体状态 |
