# card_race — PG 表定义

`card_race` 表存储种族定义（race_id → tag_id 映射 + 名称），与 `dbf.unity3d` 中 `CARD_RACE` asset 同名。全局唯一，不随版本变化——每次管道重跑时 TRUNCATE + 全量覆盖。由 `pipeline/card_race/` 写入。

多语言名称使用 `locale_text` 复合类型内联存储。

## DDL

```sql
CREATE TABLE card_race (
    race_id INTEGER PRIMARY KEY,
    tag_id  INTEGER NOT NULL,
    name    locale_text NOT NULL
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `race_id` | `INTEGER` | PK | CARD_RACE.`m_ID` | 种族 ID，对应 TAG_RACE 枚举值 |
| `tag_id` | `INTEGER` | NOT NULL | CARD_RACE.`m_isRaceTagId` | 标记"该卡是否为此种族"的 tag ID（如海盗 = 2524）。`m_isRaceTagId = 0` 的条目跳过不写入 |
| `name` | `locale_text` | NOT NULL | TAG_RACE 枚举 → `s_raceNames` → 14 locale GLOBAL.txt | 种族显示名（如 `"zhCN"` = "海盗"）。三表联结合并：`race_id → enum_name → GLOBAL_KEY → 翻译` |

## locale_text 取值

`name` 的值来源经过三层查找：

1. `enum_extractor.extract("TAG_RACE")` — `race_id → enum_name`（如 `23 → "PIRATE"`）
2. `game_strings.load_map("s_raceNames")` — `enum_name → GLOBAL_KEY`（如 `"PIRATE" → "GLOBAL_RACE_PIRATE"`）。查不到时按规律构造：`GLOBAL_RACE_<ENUM_NAME>`
3. 14 locale 各自 `GLOBAL.txt[GLOBAL_KEY]` → 翻译值。查不到则用 GLOBAL_KEY 原文兜底

## 消费者

| 模块 | 用途 |
|------|------|
| `card_field` VIEW | 种族 `enum_set` 字段求值：读取 tag 200 值得到 race_id → 查 `name` 取主种族；遍历所有 card_race 的 `tag_id`，对 `tag_value = 1` 的查 `name` 取附加种族，去重合并入集合 |
| web 搜索 | 种族筛选（`种族:海盗`） |
| web 详情面板 | 种族展示 |
