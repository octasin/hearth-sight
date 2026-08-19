# DISGUISED_TWIN (788)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，DISGUISED_TWIN（伪装的双子）可能用于使一张卡牌在客户端显示为另一张卡牌的外观，实现"变形伪装"类效果的视觉呈现。客户端代码中未找到 HasTag/GetTag/SetTag 调用，写入和核心行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1343）
```csharp
DISGUISED_TWIN = 788,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATOR_DBID | 1284 | 功能相近——CREATOR_DBID 记录创建者的 dbfId，DISGUISED_TWIN 从名称推断记录伪装目标的 dbfId |
