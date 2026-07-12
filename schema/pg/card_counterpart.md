# card_counterpart — PG 表定义

`card_counterpart` 表存储牌库等效关系——同一张牌的不同版本（如普通版和金卡版共享同一套牌构建槽位）。由 `pipeline/card_counterpart/` 写入。

## DDL

```sql
CREATE TABLE card_counterpart (
    version_id  INTEGER NOT NULL,
    src_dbf_id  INTEGER NOT NULL,
    tgt_dbf_id  INTEGER NOT NULL,
    PRIMARY KEY (version_id, src_dbf_id, tgt_dbf_id),
    FOREIGN KEY (version_id, src_dbf_id) REFERENCES card_raw(version_id, dbf_id)
);

CREATE INDEX idx_card_counterpart_rev ON card_counterpart (version_id, tgt_dbf_id);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `src_dbf_id` | `INTEGER` | NOT NULL, PK | COUNTERPART_CARDS | 主卡牌 DbfId |
| `tgt_dbf_id` | `INTEGER` | NOT NULL, PK | COUNTERPART_CARDS | 等效卡牌 DbfId |

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_counterpart_rev` | 反向查找：根据等效卡牌反查主卡牌 |

## 消费者

| 模块 | 用途 |
|------|------|
| web 详情面板 | 展示"此牌的其他版本" |
| card_image 管线 | 等效卡牌共享卡图 |
