# locale_text — PG 复合类型

> 精确 DDL 镜像：`sql/types/locale_text.sql`（复合类型唯一定义，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`locale_text` 是一个 PostgreSQL composite type，将 14 种语言的文本内联为单值。被 `card_raw` 和 `card_text` 两表共同引用，消除 locale 维度的行展开。

## DDL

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

## Field 顺序

14 个 field 按游戏内 locale 固定顺序排列，与 `pipeline/card_raw/_clean.py` 的 `LOCALES` 列表一致：

| 序号 | field | BCP-47 |
|------|-------|--------|
| 0 | `"enUS"` | English (US) |
| 1 | `"deDE"` | German |
| 2 | `"esES"` | Spanish (Spain) |
| 3 | `"esMX"` | Spanish (Mexico) |
| 4 | `"frFR"` | French |
| 5 | `"itIT"` | Italian |
| 6 | `"jaJP"` | Japanese |
| 7 | `"koKR"` | Korean |
| 8 | `"plPL"` | Polish |
| 9 | `"ptBR"` | Portuguese (Brazil) |
| 10 | `"ruRU"` | Russian |
| 11 | `"thTH"` | Thai |
| 12 | `"zhCN"` | Chinese (Simplified) |
| 13 | `"zhTW"` | Chinese (Traditional) |

## 构造

```sql
-- SQL 字面量构造
ROW('Fireball','Feuerball','Bola de fuego',...,'火球術')::locale_text

-- 提取单个 locale（标准写法：locale_get 操作符，sql/functions/locale_get.sql）
SELECT name ->> 'zhCN' FROM card_raw;
SELECT name ->> 'enUS' FROM card_raw;
```

## 使用此类型的表

| 表 | 列 | 说明 |
|----|-----|------|
| `card_raw` | `name`, `short_name`, `flavor_text`, `how_to_get` | CARD 多语言字段 |
| `card_text` | `raw_text`, `html_text`, `plain_text`, `export_text` | 渲染后卡牌描述文本 |

## 索引

单个 locale field 可通过表达式索引加速查询：

```sql
CREATE INDEX ON card_raw USING gin (((name)."zhCN") gin_trgm_ops);
CREATE INDEX ON card_raw USING gin (((name)."enUS") gin_trgm_ops);
```

## 设计决策

- **复合类型而非 JSONB**：类型安全——field 名和类型在 DDL 层确定，写错 locale 名在写入时报错而非读到脏数据
- **每 field 独立 TEXT 而非 `TEXT[]` 数组**：按名字取比按索引取更可读，且 PG 支持 `(col).field` 语法做索引和部分取用
- **field 名用小写 locale code**：与 `LOCALES` 列表一致，和 Python 侧处理保持统一。field 名保留大小写（`"zhCN"` 而非 `zhcn`）以匹配游戏数据格式
