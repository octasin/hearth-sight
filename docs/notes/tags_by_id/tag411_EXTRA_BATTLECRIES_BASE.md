# EXTRA_BATTLECRIES_BASE (411)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能控制"基础额外战吼触发次数"。

推测用法：某些卡牌效果（如"你的战吼会触发两次"）需要修改战吼的基础触发次数。此 tag 的"BASE"后缀暗示它存储的是额外战吼次数的基础值（可能区别于通过光环或其他效果动态叠加的值）。服务端在战吼结算时读取此值决定触发次数。

此 tag 在客户端 C# 代码中无任何 HasTag/GetTag/SetTag 调用，仅存在于枚举定义中。值的读写逻辑推测完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：267）
```csharp
EXTRA_BATTLECRIES_BASE = 411,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BATTLECRY | 218 | 战吼关键词本身，本 tag 控制战吼的额外触发次数 |
