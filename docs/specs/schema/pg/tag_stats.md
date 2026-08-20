# tag_stats — PG 表定义

> 精确 DDL 镜像：`sql/schema/tag_stats.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`tag_stats` 存储每个 tag 在每个游戏版本的拥有卡牌数。预计算聚合表，由 `pipeline/tag_stats/` 写入，每次管道重跑时增量 INSERT 缺失版本。

`tag_stats` 存储每个 tag 在每个游戏版本的拥有卡牌数。预计算聚合表，由 `pipeline/tag_stats/` 写入，每次管道重跑时 TRUNCATE + INSERT 全量覆盖。

## DDL

```sql
CREATE TABLE tag_stats (
    tag_id         INTEGER NOT NULL,
    version_id     INTEGER NOT NULL REFERENCES version(id),
    card_count     INTEGER NOT NULL,
    non_zero_count INTEGER NOT NULL,
    eq1_count      INTEGER NOT NULL,
    distinct_count INTEGER NOT NULL,
    PRIMARY KEY (tag_id, version_id)
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `tag_id` | `INTEGER` | PK | `card_tag.tag_id` | tag ID |
| `version_id` | `INTEGER` | PK, FK → `version(id)` | `card_tag.version_id` | 游戏版本 ID |
| `card_count` | `INTEGER` | NOT NULL | `COUNT(*)` | 该 tag 在该版本的出现次数（含 value=0） |
| `non_zero_count` | `INTEGER` | NOT NULL | `COUNT(*) FILTER (WHERE origin_value != 0)` | origin_value 非 0 的卡牌数。value=0 与 tag 不存在返回 0 语义相同，故单独统计 |
| `eq1_count` | `INTEGER` | NOT NULL | `COUNT(*) FILTER (WHERE origin_value = 1)` | origin_value = 1 的卡牌数。若 eq1 = non_zero 则可判定该 tag 为 bool |
| `distinct_count` | `INTEGER` | NOT NULL | `COUNT(DISTINCT origin_value)` | 不同 origin_value 的个数。2 → 很可能是 bool，10 左右 → 可能是 enum，上百 → scalar |

## 消费者

| 模块 | 用途 |
|------|------|
| `web` Tag Editor | 版本趋势图：`SELECT v.version_name, tvc.card_count FROM tag_stats tvc JOIN version v ON v.id = tvc.version_id WHERE tvc.tag_id = %s ORDER BY v.id` |
