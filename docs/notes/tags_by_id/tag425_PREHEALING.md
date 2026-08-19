# PREHEALING (425)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 标记实体处于"预治疗"阶段——治疗已触发但尚未结算的中间状态。与 `PREDAMAGE`（318）命名模式对称，推测两者同属事件处理的中预阶段框架。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：417）
```csharp
PREHEALING = 425,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PREDAMAGE | 318 | 枚举相邻，命名模式对称（PRE + 动作），推测同属事件预阶段机制 |
