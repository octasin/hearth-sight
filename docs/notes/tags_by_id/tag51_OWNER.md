# OWNER (51)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：标记实体的原始拥有者——该实体最初属于哪个玩家。值是玩家的 player ID。

与 CONTROLLER(50) 的关键区别（从名称和两者 ID 紧邻关系推断）：
- **OWNER**：实体创建时的原始拥有者，对局中不随控制权转移而改变。决定卡牌进谁的墓地、消灭时归属谁。
- **CONTROLLER**：当前控制者，可被心灵控制等效果转移。控制权变更时 CONTROLLER 更新但 OWNER 不变。

客户端代码中无 HasTag/GetTag/SetTag 调用——此值由服务端在实体创建时写入，对局中不改变。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：583）
```csharp
OWNER = 51,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CONTROLLER | 50 | 当前控制者——可被效果转移；OWNER 始终指向原始拥有者。ID 紧邻 |
