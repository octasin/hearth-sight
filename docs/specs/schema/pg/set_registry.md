# set_registry — PG 表定义

> 精确 DDL 镜像：`sql/schema/set_registry.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`set_registry` 存储系列元数据。由 `pipeline/set_registry/` 写入自动字段，编辑器管理 `is_wild` / `is_standard`。管线对已有 set 只 UPDATE 自动字段，不覆盖两个开关。

`name` 不存此表——消费端从 `tag_enum` 的 `s_setNames` variant 查询。

## DDL

```sql
CREATE TABLE set_registry (
    set_id              INTEGER PRIMARY KEY,
    is_wild             BOOLEAN NOT NULL DEFAULT false,
    is_standard         BOOLEAN NOT NULL DEFAULT false,
    enum_name           TEXT,
    release_order       INTEGER,
    is_collectible      BOOLEAN,
    is_expansion        BOOLEAN,
    craftable_when_wild BOOLEAN,
    set_filter_event    TEXT,
    standard_event      TEXT
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `set_id` | `INTEGER` | PK | CARD_SET.`m_ID` | 系列 ID |
| `is_wild` | `BOOLEAN` | NOT NULL, DEFAULT false | 管道推导 + 人工 | 是否可参与狂野构筑。管道对新系列写默认值，已有记录不覆盖 |
| `is_standard` | `BOOLEAN` | NOT NULL, DEFAULT false | 管道推导 + 人工 | 是否属于标准模式。同上保护逻辑 |
| `enum_name` | `TEXT` | — | TAG_CARD_SET 枚举 | C# 枚举名，如 `ICECROWN`。查不到为 NULL |
| `release_order` | `INTEGER` | — | CARD_SET.`m_releaseOrder` | 发布顺序 |
| `is_collectible` | `BOOLEAN` | — | CARD_SET.`m_isCollectible` | 是否可收藏 |
| `is_expansion` | `BOOLEAN` | — | CARD_SET.`m_isExpansionCardSet` | 是否为扩展包系列 |
| `craftable_when_wild` | `BOOLEAN` | — | CARD_SET.`m_craftableWhenWild` | 退环境后是否可合成 |
| `set_filter_event` | `TEXT` | — | CARD_SET.`m_setFilterEvent` → EventMap | 收藏过滤事件 key。查不到为 `""` |
| `standard_event` | `TEXT` | — | CARD_SET.`m_standardEvent` → EventMap | Rotation 事件 key。查不到为 `""` |

## 写入策略

管线在先，编辑器在后：

- **管线**：INSERT … ON CONFLICT (set_id) DO UPDATE SET（自动字段）。`is_wild` / `is_standard` 仅在新 set（INSERT）时写入默认值，已有 set（UPDATE）不碰
- **编辑器**：UPDATE `is_wild` / `is_standard`，不碰自动字段

## 消费者

| 模块 | 用途 |
|------|------|
| `web` Set Editor | 列表展示 + toggle 编辑 |
| `web` 搜索 | `is_standard` 过滤，替代当前 IN 列表拼接 |
| TAG_CARD_SET 枚举 | `enum_name` 反向查找 |
| `s_cardSetNames` | `name` 查询（`tag_enum` 表，variant = `s_setNames`） |
