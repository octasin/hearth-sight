# CARDTEXT_ENTITY_AS_NUMBERS (2802)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：此 tag 位于 `CARDTEXT_ENTITY_*` 系列中（CARDTEXT_ENTITY_0 至 CARDTEXT_ENTITY_9，ID 2655-2664，用于卡牌描述文本中的实体占位符替换）。`CARDTEXT_ENTITY_AS_NUMBERS` 从名称看是此系列的显示模式开关——当激活时，推测将实体名称替换为数字编号显示（而非名称文本）。

具体功能、使用场景和消费代码路径均不可得——客户端代码中无 HasTag/GetTag/SetTag 调用，CARD_TAG 中无记录。可能是全局 UI 设置而非卡牌级 tag，由服务端或特定游戏模式控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：547）
```csharp
// Token: 0x04010A87 RID: 68231
CARDTEXT_ENTITY_AS_NUMBERS = 2802,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTEXT_ENTITY_0 | 2655 | 同系列 tag（2655-2664 对应 _0 至 _9），用于卡牌文本中实体占位符替换。CARDTEXT_ENTITY_AS_NUMBERS 推测为此系列的显示模式切换开关 |
| CARDTEXT_ENTITY_1 | 2656 | 同系列——依次递增至 CARDTEXT_ENTITY_9 (2664) |
