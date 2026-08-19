# CANT_DAMAGE (222)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录
> **Tier 2**

## 机制

从名称推断：CANT_DAMAGE 标记实体"无法造成伤害"——推测为服务端用的限制 tag，阻止拥有此 tag 的实体对任何目标造成伤害。客户端代码中无任何 HasTag/GetTag/SetTag 引用，dbf 也无任何记录。行为完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：897）
```csharp
CANT_DAMAGE = 222,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_HEAL | 221 | 同系列 CANT_ 限制 tag——相邻枚举值，CANT_HEAL 阻止被治疗，CANT_DAMAGE 阻止造成伤害 |
| CANT_REMOVE_FROM_GAME | 224 | 相邻枚举值的 CANT_ 系列限制 tag |
