# HEALTH_MINIMUM (337)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，HEALTH_MINIMUM 可能设置或标记一个实体的最低生命值。推测用于实现"生命值不低于 X"类效果——即某些卡牌效果可以将随从的生命值降低但不能低于一个下限。

客户端代码中未找到此 tag 的消费逻辑，CARD_TAG.json 中无记录，dbf 中也无记录。无法确认此 tag 是否在实际游戏中被使用——可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1139）
```csharp
HEALTH_MINIMUM = 337,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOW_HEALTH_THRESHOLD | 353 | 推测：从名称推断，两者均涉及生命值边界——HEALTH_MINIMUM 设下限（生命值不能低于），LOW_HEALTH_THRESHOLD 设低血量阈值（生命值低于时触发效果） |

注意：该关联完全是推测，无代码或数据证据支撑。
