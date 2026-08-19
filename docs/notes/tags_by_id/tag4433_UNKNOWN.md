# UNKNOWN_4433 (4433)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (SUBSET_RULE) | `_query_card_tag.py` → 0 cards
> 🔴 纯服务端

## 机制

此 tag 不在 `GAME_TAG.cs` 枚举中——客户端代码完全没有引用。从名称无法推断含义（名称为 UNKNOWN，dbf 中无对应的名称映射）。

dbf 中的唯一记录在 `SUBSET_RULE.json`：子集 19429 的过滤规则指定 `m_tagId=4433, m_minValue=1, m_maxValue=1, m_ruleType=1`。该规则将 tag 4433 值为 1 的卡牌纳入子集 19429。子集 19429 自身仅包含 `m_includeAllCounterpartCards=0`，无更多描述信息。

推测此 tag 可能是服务端内部使用的标记，用于子集筛选。无 CARD_TAG 记录说明没有卡牌静态携带此 tag——值由服务端运行时设置。

## 代码引用

### 无 GAME_TAG.cs 定义

此 tag ID 4433 在 `GAME_TAG.cs` 中不存在对应枚举条目。相邻 tag：
- 4423: `BACON_HERO_QUEST_REWARD_SDN1`
- 4439: `HERO_CANT_BE_DESTROYED`

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| SUBSET_RULE | 1 | 子集 19429，规则：tag 4433 = 1 |
| CARD_TAG | 0 | 无卡牌静态携带此 tag |

## 关联 tag

无明确关联 tag。
