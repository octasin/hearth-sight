# card_race — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_race.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_race` 表存储种族定义（race_id → tag_id 映射 + 排序），与 `dbf.unity3d` 中 `CARD_RACE` asset 同名。纯映射表——种族名翻译统一走 `tag_enum WHERE enum_class='TAG_RACE' AND variant='s_raceNames'`。全局唯一，不随版本变化——每次管道重跑时 DROP TABLE + CREATE TABLE + INSERT 全量覆盖。由 `pipeline/card_race/` 写入。

## DDL

```sql
CREATE TABLE card_race (
    race_id    INTEGER PRIMARY KEY,
    tag_id     INTEGER NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT -1
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `race_id` | `INTEGER` | PK | CARD_RACE.`m_ID` | 种族 ID，对应 TAG_RACE 枚举值 |
| `tag_id` | `INTEGER` | NOT NULL | CARD_RACE.`m_isRaceTagId` | 标记"该卡是否为此种族"的 tag ID（如海盗 = 2524）。`m_isRaceTagId = 0` 的条目跳过不写入 |
| `sort_order` | `INTEGER` | NOT NULL, DEFAULT -1 | 反编译 `EntityBase.SortRaceList()` 硬编码数组抽取 | 双种族渲染时的排序优先级。0 最前，11 最后。-1（默认）= 不在硬编码数组中/抽取失败 |

## 消费者

| 模块 | 用途 |
|------|------|
| web 搜索 / 详情面板（代码实时求值） | special `race` 规则：tag 200 → race_id + 所有 card_race 的 `value = 1` → race_id，按 `sort_order, race_id` 排序 |
| web 搜索 | 启动时从 `tag_enum` 加载 `{label_zhCN: value}` 反向映射（`WHERE enum_class='TAG_RACE' AND variant='s_raceNames'`），`种族:海盗` → `race_id = ANY(race)` |
| web 详情面板 | 实时求值 race 列表后，批量查 `tag_enum.label`（`WHERE enum_class='TAG_RACE' AND variant='s_raceNames'`），列表天然已排序 |
