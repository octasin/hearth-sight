# COPIED_FROM_ENTITY_ID (1565)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"COPIED_FROM_ENTITY_ID" 存储复制来源实体的 Entity ID。"COPIED_FROM" 暗示此 tag 追踪复制/克隆关系——当一个实体被复制（如法术"复制对手手牌中的一张随从"、随从"复制一个友方随从"等效果），此 tag 记录源实体的 ID。

推测用途：(1) 结算逻辑——判断"复制品是否来自某实体"以触发联动效果；(2) 调试/日志——追踪复制链；(3) 视觉标记——显示"复制自 X 的效果"。

此 tag 的枚举值 1565 位于 1500+ 区段。客户端无代码引用，dbf 无记录，行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：705）
```csharp
COPIED_FROM_ENTITY_ID = 1565,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATOR | 191 | 同域——实体创建者标记，COPIED_FROM_ENTITY_ID 可能是更具体的复制来源追踪（推测） |
| COPY_ENTITY_ID | 不详 | 同域——复制目标实体 ID（推测） |
