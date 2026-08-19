# TAUNT_READY (306)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

> **三无 tag**：无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：TAUNT_READY 推测为嘲讽（Taunt）机制的"就绪"状态标记。"READY"暗示嘲讽效果的激活存在时序——推测随从入场后嘲讽效果并非瞬时生效，TAUNT_READY 用于标记嘲讽效果是否已完成激活。

客户端代码不可得，实际写入逻辑和精确触发时机由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：779）
```csharp
TAUNT_READY = 306,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAUNT | 190 | 嘲讽的核心标记——TAUNT_READY 是其"就绪/激活"子状态 |
| STEALTH_READY | 307 | 同模式——潜行的"就绪"状态，GAME_TAG.cs 中枚举位置相邻 |
