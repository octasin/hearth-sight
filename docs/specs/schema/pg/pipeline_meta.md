# pipeline_meta — PG 表定义

> 精确 DDL 镜像：`sql/schema/pipeline_meta.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`pipeline_meta` 表存储全量覆盖型 pipeline step 的版本元数据。与按版本分区（`version_id` 在 PK 中）的表不同，`card_race`、`keyword_text` 等表全量覆盖无版本列，通过此表记录"当前数据来自哪个版本"。

## DDL

```sql
CREATE TABLE pipeline_meta (
    table_name   TEXT PRIMARY KEY,
    version_name TEXT NOT NULL,
    core_hash    TEXT NOT NULL,
    refreshed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `table_name` | `TEXT` | PK | 硬编码 | 对应的数据表名（如 `'card_race'`、`'keyword_text'`、`'set_registry'`） |
| `version_name` | `TEXT` | NOT NULL | PG `version` 表 | 数据对应的游戏版本名 |
| `core_hash` | `TEXT` | NOT NULL | PG `version` 表 | 数据对应的 core_hash |
| `refreshed_at` | `TIMESTAMPTZ` | NOT NULL | `now()` | 最后刷新时间戳 |

## 当前 entry

| `table_name` | pipeline step |
|---------------|---------------|
| `card_race` | `pipeline/card_race/` |
| `bacon_subset_race` | `pipeline/card_race/`（同 step 双表写入，spec 见 bacon_subset_race.md） |
| `keyword_text` | `pipeline/keyword_text/` |
| `card_counterpart` | `pipeline/card_counterpart/` |
| `card_related` | `pipeline/card_related/` |
| `tag_enum` | `pipeline/tag_enum/` |
| `tag_stats` | `pipeline/tag_stats/` |
| `version_stats` | `pipeline/version_stats/` |
| `set_registry` | `pipeline/set_registry/` |

## 消费者

| 模块 | 用途 |
|------|------|
| 全量覆盖型 pipeline step | 写入后 UPSERT 一行记录当前版本 |
| 调试/运维 | 查询"这张表的数据是哪个版本的" |
