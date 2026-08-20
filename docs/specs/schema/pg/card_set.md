# card_set — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_set.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_set` 表存储每张卡牌在每个版本中的系列归属。从 `CARD_SET_TIMING` dbf asset 提取，与 `card_asset_data` 一一对应。由 `pipeline/card_asset_data/` 写入。

## DDL

```sql
CREATE TABLE card_set (
    version_id   INTEGER NOT NULL,
    dbf_id       INTEGER NOT NULL,
    set_id       INTEGER,
    PRIMARY KEY (version_id, dbf_id),
    FOREIGN KEY (version_id) REFERENCES version(id)
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK, FK → `version.id` | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | 管线 | 卡牌 DbfId，与 `card_asset_data.m_id` 等值 |
| `set_id` | `INTEGER` | NULL | `CARD_SET_TIMING` | 系列 ID，过滤去重后的归属。无归属时为 NULL |

## 分区

随 `card_asset_data` 一起按 `version_id` LIST 分区，每版本一个子表：

```sql
CREATE TABLE card_set (...) PARTITION BY LIST (version_id);

CREATE TABLE IF NOT EXISTS card_set_v{version_id}
    PARTITION OF card_set FOR VALUES IN ({version_id});
```

分区数量、生命周期与 `card_asset_data` 完全同步——同一个 version_id 的分区同时创建、同时存在。

## 索引

| 索引 | 用途 |
|------|------|
| `card_set_pkey` | PK `(version_id, dbf_id)` — 单版本精确查找 + 分区裁剪 |
| `card_set_set_id_idx` | `set_id` — 按系列查询（如 "标准模式" 过滤所有属于某系列的卡牌） |
| `idx_card_set_dbf_id` | `dbf_id` — 跨版本历史查询（单卡系列归属变更） |
## 与 card_asset_data 的关系

`card_set` 与 `card_asset_data` 是 1:1 关系，共享 `(version_id, dbf_id)` 主键。`set_id` 从 `card_asset_data` 中拆出以减少宽表宽度、消除 asset 属性中 `order = -1` 的配置约定。

需要同时获得 asset 数据和 set_id 时，JOIN 两个表的主键即可——开销等同于查单表（同 PK hash join）。

## 消费者

| 模块 | 用途 |
|------|------|
| web 搜索 / 详情面板（代码实时求值） | `set_id` 直读 `card_asset_data.set_id` 列，无需预 JOIN |
| `card_snapshot` | 读取 `set_id` 写入 JSONB `card` 段 |
| `set_registry` | `set_id` → `set_registry` JOIN |
| web 搜索 | `card_set` 表查系列 dbf_id 集合，配合 `card_asset_data.set_id` 列过滤 |
| card_detail | `set_info` 属性用 `set_id` 查 `set_registry` |
