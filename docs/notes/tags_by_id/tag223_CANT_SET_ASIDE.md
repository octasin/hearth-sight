# CANT_SET_ASIDE (223)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录
> **Tier 2**

## 机制

从名称推断：CANT_SET_ASIDE 标记实体"无法被移入暂存区"——推测为服务端用于阻止实体进入 SETASIDE 区域（如抉择暂存、触发前暂存）。客户端代码中无任何 HasTag/GetTag/SetTag 引用，dbf 也无任何记录。行为完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：895）
```csharp
CANT_SET_ASIDE = 223,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_REMOVE_FROM_GAME | 224 | 相邻枚举值的 CANT_ 系列限制 tag |
| CANT_DAMAGE | 222 | 相邻枚举值的 CANT_ 系列限制 tag |
