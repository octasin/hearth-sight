# card_counterpart — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_counterpart.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_counterpart` 表存储牌库等效关系——多张卡是"同一张牌"的不同版本（如不同时期的树人），组牌时互相替代。仅绑定当前版本，每次管道重跑时 TRUNCATE + 全量覆盖。由 `pipeline/card_counterpart/` 写入。

## DDL

```sql
CREATE TABLE card_counterpart (
    src_dbf_id  INTEGER NOT NULL,
    tgt_dbf_id  INTEGER NOT NULL,
    PRIMARY KEY (src_dbf_id, tgt_dbf_id)
);

CREATE INDEX idx_card_counterpart_rev ON card_counterpart (tgt_dbf_id);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `src_dbf_id` | `INTEGER` | NOT NULL, PK | COUNTERPART_CARDS | 主卡牌 DbfId |
| `tgt_dbf_id` | `INTEGER` | NOT NULL, PK | COUNTERPART_CARDS | 等效卡牌 DbfId |

无 FK —— `card_raw` 的 PK 含 `version_id`，全量覆盖表无法建立单列 FK。孤儿检测由管道代码完成。

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_counterpart_rev` | 反向查找：根据等效卡牌反查主卡牌 |

## 消费者

| 模块 | 用途 |
|------|------|
| web 详情面板 | 展示"此牌的其他版本" |
| card_image 管线 | 等效卡牌共享卡图 |
