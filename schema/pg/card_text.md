# card_text — PG 表定义

`card_text` 表存储卡牌文本的渲染结果。由 `pipeline/card_text/` 写入，多语言各一行。

## DDL

```sql
CREATE TABLE card_text (
    version_id        INTEGER NOT NULL,
    dbf_id            INTEGER NOT NULL,
    text_builder_type INTEGER NOT NULL,
    locale            TEXT NOT NULL,
    raw_text          TEXT NOT NULL DEFAULT '',
    html_text         TEXT NOT NULL DEFAULT '',
    plain_text        TEXT NOT NULL DEFAULT '',
    export_text       TEXT NOT NULL DEFAULT '',

    PRIMARY KEY (version_id, dbf_id, locale),
    FOREIGN KEY (version_id) REFERENCES version(id) ON DELETE CASCADE,
    FOREIGN KEY (version_id, dbf_id) REFERENCES card_raw(version_id, dbf_id) ON DELETE CASCADE
);

CREATE INDEX idx_card_text_v_loc_type ON card_text (version_id, locale, text_builder_type);
CREATE INDEX idx_card_text_plain_trgm ON card_text USING gin (plain_text gin_trgm_ops);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `text_builder_type` | `INTEGER` | NOT NULL | 反编译代码 | card_text_renderer 的子类标识，区分随从/法术/武器等文本格式 |
| `locale` | `TEXT` | NOT NULL, PK | 语言 | 如 `zhCN`、`enUS` |
| `raw_text` | `TEXT` | NOT NULL DEFAULT '' | CARD.`m_textInHand` | 原始模板文本，含 `$1`/`$2` 占位符和 `<b>` 标签 |
| `html_text` | `TEXT` | NOT NULL DEFAULT '' | 渲染产物 | 含 HTML 标签的格式化文本 |
| `plain_text` | `TEXT` | NOT NULL DEFAULT '' | 渲染产物 | 纯文本，搜索匹配目标 |
| `export_text` | `TEXT` | NOT NULL DEFAULT '' | 渲染产物 | 供导出使用的纯文本 |

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_text_v_loc_type` | web 按版本 + locale + 文本类型筛选 |
| `idx_card_text_plain_trgm` | web 描述文本全文搜索 ILIKE（依赖 `pg_trgm` 扩展） |

## 消费者

| 模块 | 用途 |
|------|------|
| web 搜索 | 全文搜索（`plain_text` ILIKE）、字段限定查询（`描述:战吼`） |
| 详情面板 | 卡牌描述文本展示 |
