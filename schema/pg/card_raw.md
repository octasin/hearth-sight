# card_raw — PG 表定义

`card_raw` 表存储 CARD asset 的原始存档。由 `pipeline/card_raw/` 写入，是 `card_asset_data` 的数据源。除此之外不被任何下游直接引用——查询和 JOIN 走 `card_asset_data`。

## DDL

```sql
CREATE TABLE card_raw (
    version_id   INTEGER NOT NULL REFERENCES version(id),
    m_id         INTEGER NOT NULL,
    data         JSONB NOT NULL,
    PRIMARY KEY (version_id, m_id)
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, FK → `version.id` | PG `version` 表 | 版本锚点 |
| `m_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `data` | `JSONB` | NOT NULL | CARD asset 清洗后 typetree | CARD 记录的完整清洗结果，自包含 |

`data` 是清洗后的 CARD asset 数据——locale 字段已展开为 `{locale: text}` 对象，Event 字段已转为事件名字符串。JSONB 保持自包含，不依赖外部数据即可理解。

## 消费者

| 模块 | 用途 |
|------|------|
| `card_asset_data` | FK 引用 + 读取 `data` 展开为列 |

> 下游表（`card_tag`、`card_text`、`card_counterpart`、`card_related`）不再直接引用 `card_raw`——FK 改为引用 `card_asset_data`。
