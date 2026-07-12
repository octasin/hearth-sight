# card_locale — PG 表定义

`card_locale` 表存储卡牌的多语言文本。由 `pipeline/card_raw/` 管道在同一事务中产出，与 `card_raw` 保证一致。web 高频查询走此窄表，不碰 `card_raw.data` JSONB。

## DDL

```sql
CREATE TABLE card_locale (
    version_id   INTEGER NOT NULL,
    dbf_id       INTEGER NOT NULL,
    locale       TEXT NOT NULL,
    name         TEXT NOT NULL DEFAULT '',
    short_name   TEXT NOT NULL DEFAULT '',
    flavor_text  TEXT NOT NULL DEFAULT '',
    how_to_get   TEXT NOT NULL DEFAULT '',

    PRIMARY KEY (version_id, dbf_id, locale),
    FOREIGN KEY (version_id, dbf_id) REFERENCES card_raw(version_id, dbf_id)
);

CREATE INDEX idx_card_locale_v_loc_name ON card_locale (version_id, locale, name);
CREATE INDEX idx_card_locale_name_trgm ON card_locale USING gin (name gin_trgm_ops);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `locale` | `TEXT` | NOT NULL, PK | 14 种语言之一 | 如 `zhCN`、`enUS` |
| `name` | `TEXT` | NOT NULL DEFAULT '' | `m_name[locale]` | 卡牌名 |
| `short_name` | `TEXT` | NOT NULL DEFAULT '' | `m_shortName[locale]` | 短名 |
| `flavor_text` | `TEXT` | NOT NULL DEFAULT '' | `m_flavorText[locale]` | 趣闻 |
| `how_to_get` | `TEXT` | NOT NULL DEFAULT '' | `m_howToGetCard[locale]` | 获取方式 |

同一条 CARD 记录产出最多 14 行（每种语言一行）。某 locale 某字段无文本时该字段为 `""`。

`card_raw.data` JSONB 中保留原多语言字段——`card_locale` 是冗余抽取，`card_raw.data` 保持自包含。

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_locale_v_loc_name` | web 按版本 + locale 查卡名排序 |
| `idx_card_locale_name_trgm` | web 名称全文搜索 ILIKE（依赖 `pg_trgm` 扩展） |

## 消费者

| 模块 | 用途 |
|------|------|
| web 搜索 | 全文搜索（`name` ILIKE）、精确匹配（`name =`） |
| web 搜索 | 字段限定查询（`名称:=火球术`） |
| 详情面板 | 卡牌名、趣闻、获取方式展示 |
