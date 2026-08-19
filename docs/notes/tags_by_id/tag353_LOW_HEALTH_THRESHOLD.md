# LOW_HEALTH_THRESHOLD (353)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，LOW_HEALTH_THRESHOLD 可能定义一个"低生命值"的阈值（threshold）——当实体的生命值低于此阈值时触发某些效果。与 HEALTH_MINIMUM (337) 的区别推测：HEALTH_MINIMUM 设下限（生命值不能低于此值），LOW_HEALTH_THRESHOLD 设触发阈值（生命值低于此值时触发效果）。

客户端代码中未找到此 tag 的消费逻辑，CARD_TAG.json 中无记录，dbf 中也无记录。无法确认此 tag 是否在实际游戏中被使用——可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。

GAME_TAG.cs 中相邻枚举值为 `FORCED_PLAY = 352` 和 `SPELLPOWER_DOUBLE = 356`，与 LOW_HEALTH_THRESHOLD 无明显语义关联。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1127）
```csharp
LOW_HEALTH_THRESHOLD,
```
枚举值隐式递增自 `FORCED_PLAY = 352`，因此 `LOW_HEALTH_THRESHOLD = 353`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALTH_MINIMUM | 337 | 推测：从名称推断，两者均涉及生命值边界——HEALTH_MINIMUM 设下限（生命值不能低于），LOW_HEALTH_THRESHOLD 设低血量阈值（低于时触发）。注意两者数值相近（337 vs 353）但 GAME_TAG.cs 中定义位置不连续 |

注意：该关联完全是推测，无代码或数据证据支撑。
