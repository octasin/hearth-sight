# WAS_DISCOVER_OPTION (2509)

> **三无 tag**：`_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，WAS_DISCOVER_OPTION 是一个布尔标记，可能用于记录某张卡牌曾被作为 Discover（发现）选项出现。推测用于追踪卡牌来源，或防止同一卡牌被重复 Discover。具体写入和读取逻辑由服务端控制，客户端代码不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1235）
```csharp
WAS_DISCOVER_OPTION = 2509,
```

## 关联 tag

无明确关联 tag。
