# card_related — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_related.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_related` 表存储卡牌关联关系——衍生、召唤、变形等有向关系。仅绑定当前版本，每次管道重跑时 TRUNCATE + 全量覆盖。由 `pipeline/card_related/` 写入。

## DDL

```sql
CREATE TABLE card_related (
    src_dbf_id  INTEGER NOT NULL,
    tgt_dbf_id  INTEGER NOT NULL,
    PRIMARY KEY (src_dbf_id, tgt_dbf_id)
);

CREATE INDEX idx_card_related_rev ON card_related (tgt_dbf_id);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `src_dbf_id` | `INTEGER` | NOT NULL, PK | RELATED_CARDS | 源卡牌 DbfId |
| `tgt_dbf_id` | `INTEGER` | NOT NULL, PK | RELATED_CARDS | 关联目标卡牌 DbfId |

无 FK —— `card_raw` 的 PK 含 `version_id`，全量覆盖表无法建立单列 FK。孤儿检测由管道代码完成。

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_related_rev` | 反向查找：根据关联目标反查源卡牌 |

## 消费者

| 模块 | 用途 |
|------|------|
| web 详情面板 | 展示衍生/召唤/变形关联卡牌 |
