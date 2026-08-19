# FX_DATANUM_2 (3077)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：FX_DATANUM_2 是特效数据参数 tag（FX = Special Effects，DATANUM = Data Number）。属于 `FX_DATANUM_*` 系列（FX_DATANUM_1 = 1436, FX_DATANUM_2 = 3077, FX_DATANUM_3 = 3109），ID 不连续说明各 tag 在不同版本中逐步添加。从命名推断用于在 power 脚本中向客户端传递特效相关数值参数，但客户端代码中未发现消费端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1933）
```csharp
FX_DATANUM_2 = 3077,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FX_DATANUM_1 | 1436 | 同系列 tag——特效数据参数 1 |
| FX_DATANUM_3 | 3109 | 同系列 tag——特效数据参数 3 |
