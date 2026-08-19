# HERO_ENTITY (27)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：指向玩家英雄实体的引用 tag。推测挂载在 Player 实体上，值存储该玩家 Hero 实体的 entity ID，用于从 Player 反向定位到 Hero。与 CONTROLLER(50) 呈反向关系：CONTROLLER 挂在 Hero/Minion 上指向所属 Player，HERO_ENTITY 挂在 Player 上指向 Hero。

客户端代码中无 HasTag/GetTag/SetTag 调用——实体关联逻辑由服务端管理。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：193）
```csharp
HERO_ENTITY = 27,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CONTROLLER | 50 | 反向关系——CONTROLLER 挂在 Hero/Minion 等实体上指向所属 Player，HERO_ENTITY 是正向指针（Player→Hero） |
