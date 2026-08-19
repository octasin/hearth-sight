# DEFINITION (52)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称和与 ENTITY_ID(53)、HISTORY_PROXY(54) 的 ID 紧邻关系推断：标记实体的身份类型——区分"定义体"（真实游戏实体）和"代理体/历史体"（视觉/历史系统中的占位实体）。

推测的实体身份分类：
- 定义体：携带完整 tag 数据和游戏状态，是实际存在于游戏世界中的真实实体
- 非定义体：Power 历史流中的快照实体或视觉代理实体，不参与实时游戏逻辑

客户端代码中无 HasTag/GetTag/SetTag 调用——实体身份分类逻辑由服务端管理。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：581）
```csharp
DEFINITION = 52,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENTITY_ID | 53 | 同属实体基本属性簇——ENTITY_ID 为实体唯一标识符，DEFINITION 标记身份类型 |
| HISTORY_PROXY | 54 | 同属实体基本属性簇——代理体通过 HISTORY_PROXY 指向对应定义体 |
| OWNER | 51 | 同属实体基本属性簇——OWNER 记录实体原始拥有者 |
