# FX_DATANUM_3 (3109)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：FX_DATANUM_3 是特效系统（FX = Effects）的通用数据容器，推测用于存储特效相关的第三个数据参数。"FX_DATANUM" 前缀暗示存在 FX_DATANUM_1、FX_DATANUM_2 等系列 tag，共同构成特效参数组。具体存储什么类型的特效数据由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1935）

```csharp
FX_DATANUM_3 = 3109,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FX_DATANUM_1 | — | 推测同为 FX_DATANUM 系列特效参数 tag（名称前缀一致） |
| FX_DATANUM_2 | — | 推测同为 FX_DATANUM 系列特效参数 tag（名称前缀一致） |
