# card_related — PG 表定义

`card_related` 表存储卡牌关联关系——衍生、召唤、变形等关系。由 `pipeline/card_related/` 写入。

## DDL

```sql
CREATE TABLE card_related (
    version_id  INTEGER NOT NULL,
    src_dbf_id  INTEGER NOT NULL,
    tgt_dbf_id  INTEGER NOT NULL,
    PRIMARY KEY (version_id, src_dbf_id, tgt_dbf_id),
    FOREIGN KEY (version_id, src_dbf_id) REFERENCES card_raw(version_id, dbf_id)
);

CREATE INDEX idx_card_related_rev ON card_related (version_id, tgt_dbf_id);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `src_dbf_id` | `INTEGER` | NOT NULL, PK | RELATED_CARDS | 源卡牌 DbfId |
| `tgt_dbf_id` | `INTEGER` | NOT NULL, PK | RELATED_CARDS | 关联目标卡牌 DbfId |

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_related_rev` | 反向查找：根据关联目标反查源卡牌 |

## 消费者

| 模块 | 用途 |
|------|------|
| web 详情面板 | 展示衍生/召唤/变形关联卡牌 |
