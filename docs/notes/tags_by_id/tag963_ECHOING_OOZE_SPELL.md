# ECHOING_OOZE_SPELL (963)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，ECHOING_OOZE_SPELL（回响软泥怪法术）可能与 Echoing Ooze（回响软泥怪）随从相关的法术效果有关——推测是某张卡牌用于标记回响软泥怪召唤/复制逻辑的内部 tag。客户端代码中未找到 HasTag/GetTag/SetTag 调用，写入和核心行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1469）
```csharp
ECHOING_OOZE_SPELL = 963,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZOMBEAST | 823 | 推测关联——同为内部设计标记类 tag（卡牌效果生成的衍生实体上设置的标记） |
