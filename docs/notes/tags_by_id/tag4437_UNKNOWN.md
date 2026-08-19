# UNKNOWN_4437 (4437)

> **三无 tag** | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

此 tag 不在 `GAME_TAG.cs` 枚举中——客户端代码完全没有引用。dbf 中也无任何记录。从名称无法推断含义（名称为 UNKNOWN）。

`grep` 确认 `GAME_TAG.cs` 中不存在 4437 的枚举条目：`4423 BACON_HERO_QUEST_REWARD_SDN1` 与 `4439 HERO_CANT_BE_DESTROYED` 之间存在编号空缺，4433-4438 皆无对应枚举。

推测此 tag 可能是预留编号或服务端内部使用的 tag，在当前版本的客户端代码和 dbf 数据中均未生效。

## 代码引用

### 无 GAME_TAG.cs 定义

此 tag ID 4437 在 `GAME_TAG.cs` 中不存在对应枚举条目。相邻 tag：
- 4423: `BACON_HERO_QUEST_REWARD_SDN1`
- 4439: `HERO_CANT_BE_DESTROYED`

## 关联 tag

无明确关联 tag。
