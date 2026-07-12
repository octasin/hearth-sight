# card_raw — PG 表定义

`card_raw` 表存储 CARD asset 的解析结果。由 `pipeline/card_raw/` 写入，是卡牌数据的核心表，被所有下游表和查询 JOIN。

## DDL

```sql
CREATE TABLE card_raw (
    version_id   INTEGER NOT NULL REFERENCES version(id),
    dbf_id       INTEGER NOT NULL,
    set_id       INTEGER,
    guid         TEXT,
    artist_name  TEXT,
    data         JSONB NOT NULL,
    PRIMARY KEY (version_id, dbf_id)
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, FK → `version.id` | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `set_id` | `INTEGER` | NULL | CARD_SET_TIMING | 系列 ID，过滤去重后的归属。无归属时为 NULL |
| `guid` | `TEXT` | NULL | CARD.`m_noteMiniGuid` | 跨版本稳定的卡牌标识。可能存在 NULL（部分旧卡无 GUID） |
| `artist_name` | `TEXT` | NULL | CARD.`m_artistName` | 画师署名，单字符串（非多语言） |
| `data` | `JSONB` | NOT NULL | CARD asset typetree | CARD 记录的清洗结果。多语言字段已展开、Event 字段已转换 |

`data` 保留为 JSONB 而非拆散到列：CARD asset 有 ~200 个字段且随版本增减，JSONB 不需要 schema migration。

## 消费者

| 模块 | 用途 |
|------|------|
| `card_locale` | FK 引用，同一事务写入 |
| `card_tag` | FK 引用 |
| `card_text` | FK 引用 |
| `card_counterpart` | FK 引用 |
| `card_related` | FK 引用 |
| `card_image` | 读取 dbf_id + guid 用于卡图渲染 |
| web 搜索 | FROM 基表，所有查询的入口 |
