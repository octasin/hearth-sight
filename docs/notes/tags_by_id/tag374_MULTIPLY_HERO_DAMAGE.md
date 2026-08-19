# MULTIPLY_HERO_DAMAGE (374)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 可能作为倍率乘数应用于英雄受到的伤害。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1165）
```csharp
MULTIPLY_HERO_DAMAGE = 374,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MULTIPLY_BUFF_VALUE | 375 | ID 相邻，命名模式一致（MULTIPLY_*_*），同属乘算系数体系。375 作用于 buff 数值而非英雄伤害 |
