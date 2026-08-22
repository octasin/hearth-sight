# card_locale — PG 表定义（已废弃）

> **此表已废弃。** 多语言文本已通过 `locale_text` composite type 内联到主表列中（现 `card_asset_data`），不再需要独立的 `card_locale` 表。参见 `specs/schema/pg/card_asset_data.md`。

原表结构保留作为历史记录：

## 原 DDL（废弃）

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
```

## 迁移说明

`card_locale` 的 14 行/卡被合并为 `card_raw` 上的 4 个 `locale_text` 复合列：

| 旧 | 新 |
|----|----|
| `card_locale.name WHERE locale = 'zhCN'` | `card_raw.name ->> 'zhCN'` |
| `card_locale.name WHERE locale = 'enUS'` | `card_raw.name ->> 'enUS'` |
| `card_locale.short_name` | `(card_raw.short_name).*` |
| `card_locale.flavor_text` | `(card_raw.flavor_text).*` |
| `card_locale.how_to_get` | `(card_raw.how_to_get).*` |
