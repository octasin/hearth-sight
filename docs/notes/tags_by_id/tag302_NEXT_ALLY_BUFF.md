# NEXT_ALLY_BUFF (302)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，NEXT_ALLY_BUFF 可能标记一个实体即将在下一个友方操作中获得增益效果（buff）。名称拆解："NEXT"= 下一次、"ALLY"= 友方、"BUFF"= 增益。

需要诚实说明：由于三无（无客户端消费代码、无 dbf 记录），无法确认此 tag 是否在实际游戏中被使用。它可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。客户端无法验证。

GAME_TAG.cs 中相邻的枚举值包括：`NUM_TURNS_IN_HAND` (273)、`JADE_GOLEM` (303)、`TOMB_BOUNTY` (304) 等，但这些与 NEXT_ALLY_BUFF 无明显语义关联。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：983）
```csharp
NEXT_ALLY_BUFF = 302,
```

## 关联 tag

无明确关联 tag——三无状态下无法从数据源中建立可靠的关联关系。
