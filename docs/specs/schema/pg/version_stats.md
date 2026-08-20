# version_stats — PG 表定义

> 精确 DDL 镜像：`sql/schema/version_stats.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`version_stats` 存储每个游戏版本的卡牌总数。预计算聚合表，由 `pipeline/version_stats/` 写入，每次管道重跑时增量 INSERT 缺失版本。

## DDL

```sql
CREATE TABLE version_stats (
    version_id  INTEGER PRIMARY KEY REFERENCES version(id),
    card_count  INTEGER NOT NULL
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | PK, FK → `version(id)` | `card_asset_data.version_id` | 游戏版本 ID |
| `card_count` | `INTEGER` | NOT NULL | `COUNT(*)` | 该版本的卡牌总数 |

## 消费者

| 模块 | 用途 |
|------|------|
| `web` Tag Editor | 版本趋势图参考线：`SELECT v.version_name, vs.card_count FROM version_stats vs JOIN version v ON v.id = vs.version_id ORDER BY v.id` |
