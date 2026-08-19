# COST_DEATH (2199)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 与死亡骑士（Death Knight）职业的费用/消耗（COST）计算相关。COST 前缀表明它涉及法力值消耗或其他资源消耗，"DEATH"可能指死亡骑士职业专属的费用机制（如尸体消耗）或卡牌费用的通用标记。枚举中 COST_FROST 和 COST_UNHOLY 相邻，暗示 COST_* 系列按符文类型区分。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：405）
```csharp
COST_DEATH,
```
注意：枚举值隐式自增为 2199（前一项 COST_UNHOLY 隐式为 2198）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COST_FROST | -- | 同类——冰霜符文消耗，同属 COST_* 系列，推测为死亡骑士符文费用系统 |
| COST_UNHOLY | -- | 同类——邪恶符文消耗，同属 COST_* 系列 |
| RESOURCES_DEATH | 2195 | 同系统——死亡骑士符文资源 tag，与消耗 tag 对应 |
