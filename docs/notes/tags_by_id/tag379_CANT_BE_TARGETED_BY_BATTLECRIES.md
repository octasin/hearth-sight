# CANT_BE_TARGETED_BY_BATTLECRIES (379)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 防止实体被战吼效果指定为目标。属于 `CANT_BE_TARGETED_BY_*` 系列。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：999）
```csharp
CANT_BE_TARGETED_BY_BATTLECRIES = 379,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_TARGETED_BY_HERO_POWERS | 332 | 同系列 tag，防止被英雄技能指定 |
| UNTOUCHABLE | 448 | 更强的不可指定效果，禁用所有交互（包含战吼和英雄技能） |
