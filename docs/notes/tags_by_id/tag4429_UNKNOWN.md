# UNKNOWN (4429)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

此 tag ID（4429）在 `GAME_TAG.cs` 枚举中不存在——搜索全部 1117 个枚举项未找到匹配。`_tag_usage_index.json` 中无任何引用，全部 dbf 表（CARD_TAG、KEYWORD_TEXT、SUBSET_RULE 等）中也无记录。

推测此 ID 是 tag 编号空间中的空缺位——介于 `BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT`（4428）和后续 trinket 系列 tag（3805 起，但编号不连续）之间的间隙。也可能是旧版本中曾经使用但已废弃的 tag ID，或来自非标准数据源（如 protobuf 网络协议中定义的但 C# 枚举未收录的字段）。

## 代码引用

此 tag ID 不在 `GAME_TAG.cs` 枚举中，客户端代码中无任何引用。

## 关联 tag

无明确关联 tag。

## 值语义

无可用信息。
