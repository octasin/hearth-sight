# card_tag — PG 表定义

`card_tag` 表存储卡牌的 tag 键值对。由 `pipeline/card_tag/` 写入，是搜索筛选的主要数据源。

## DDL

```sql
CREATE TABLE card_tag (
    version_id       INTEGER NOT NULL,
    dbf_id           INTEGER NOT NULL,
    tag_id           INTEGER NOT NULL,
    tag_value        INTEGER NOT NULL,
    is_power_keyword BOOLEAN NOT NULL DEFAULT FALSE,
    is_reference     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (version_id, dbf_id, tag_id),
    FOREIGN KEY (version_id, dbf_id) REFERENCES card_asset_data(version_id, m_id)
);

CREATE INDEX idx_card_tag_v_t ON card_tag (version_id, tag_id);
CREATE INDEX idx_card_tag_v_t_v ON card_tag (version_id, tag_id, tag_value);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `tag_id` | `INTEGER` | NOT NULL, PK | CARD_TAG | tag 标识，对应 `tag_registry.toml` 的 tag ID |
| `tag_value` | `INTEGER` | NOT NULL | CARD_TAG | tag 值，语义由 `tag_registry.toml` 的 `type` 决定 |
| `is_power_keyword` | `BOOLEAN` | NOT NULL DEFAULT FALSE | CARD_TAG.`m_isPowerKeywordTag` | tag 注册表已丢弃此字段，PG 保留供调试 |
| `is_reference` | `BOOLEAN` | NOT NULL DEFAULT FALSE | CARD_TAG.`m_isReferenceTag` | tag 注册表已丢弃此字段，PG 保留供调试 |

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_tag_v_t` | web 搜索按 tag_id 筛选所有持有该 tag 的卡 |
| `idx_card_tag_v_t_v` | web 搜索按 tag_id + tag_value 精确筛选（如 `费用:5`） |

## 消费者

| 模块 | 用途 |
|------|------|
| `tag_registry` 管道 | card_count 统计 + 值校验 |
| web 搜索 | 所有 tag 字段的筛选（`费用:>5`、`职业:法师` 等） |
