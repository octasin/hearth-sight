# card_raw — PG 表定义

`card_raw` 表存储 CARD asset 的解析结果。由 `pipeline/card_raw/` 写入，是卡牌数据的核心表，被所有下游表和查询 JOIN。

多语言文本使用 PostgreSQL composite type `locale_text` 内联存储，无需独立的 `card_locale` 表。

## locale_text 复合类型

```sql
CREATE TYPE locale_text AS (
    "enUS" TEXT,
    "deDE" TEXT,
    "esES" TEXT,
    "esMX" TEXT,
    "frFR" TEXT,
    "itIT" TEXT,
    "jaJP" TEXT,
    "koKR" TEXT,
    "plPL" TEXT,
    "ptBR" TEXT,
    "ruRU" TEXT,
    "thTH" TEXT,
    "zhCN" TEXT,
    "zhTW" TEXT
);
```

14 个 field 按游戏内 locale 固定顺序排列。每个 field 存对应语言的文本，无文本时为 `""`。

## DDL

```sql
CREATE TABLE card_raw (
    version_id   INTEGER NOT NULL REFERENCES version(id),
    dbf_id       INTEGER NOT NULL,
    set_id       INTEGER,
    guid         TEXT,
    artist_name  TEXT,
    name         locale_text NOT NULL,
    short_name   locale_text NOT NULL,
    flavor_text  locale_text NOT NULL,
    how_to_get   locale_text NOT NULL,
    data         JSONB NOT NULL,
    PRIMARY KEY (version_id, dbf_id)
);

CREATE INDEX idx_card_raw_name_zhcn_trgm ON card_raw USING gin (((name)."zhCN") gin_trgm_ops);
CREATE INDEX idx_card_raw_name_enus_trgm ON card_raw USING gin (((name)."enUS") gin_trgm_ops);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, FK → `version.id` | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `set_id` | `INTEGER` | NULL | CARD_SET_TIMING | 系列 ID，过滤去重后的归属。无归属时为 NULL |
| `guid` | `TEXT` | NULL | CARD.`m_noteMiniGuid` | 跨版本稳定的卡牌标识。可能存在 NULL（部分旧卡无 GUID） |
| `artist_name` | `TEXT` | NULL | CARD.`m_artistName` | 画师署名，单字符串（非多语言） |
| `name` | `locale_text` | NOT NULL | `m_name[locale]` | 卡牌名，14 locale |
| `short_name` | `locale_text` | NOT NULL | `m_shortName[locale]` | 短名，14 locale |
| `flavor_text` | `locale_text` | NOT NULL | `m_flavorText[locale]` | 趣闻，14 locale |
| `how_to_get` | `locale_text` | NOT NULL | `m_howToGetCard[locale]` | 获取方式，14 locale |
| `data` | `JSONB` | NOT NULL | CARD asset typetree | CARD 记录的清洗结果。多语言字段仍保留（data 自包含） |

`data` 保留为 JSONB 而非拆散到列：CARD asset 有 ~200 个字段且随版本增减，JSONB 不需要 schema migration。4 个 locale_text 列是高频查询字段的冗余抽取——查询走列，完整数据在 data。

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_raw_name_zhcn_trgm` | web 中文名称全文搜索 ILIKE |
| `idx_card_raw_name_enus_trgm` | web 英文名称全文搜索 ILIKE |

## 消费者

| 模块 | 用途 |
|------|------|
| `card_tag` | FK 引用 |
| `card_text` | FK 引用 |
| `card_counterpart` | FK 引用 |
| `card_related` | FK 引用 |
| `card_image` | 读取 dbf_id + guid + name 用于卡图渲染 |
| web 搜索 | FROM 基表，所有查询的入口；名称/趣闻等直接取列 |
