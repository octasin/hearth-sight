# card_asset_data — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_asset_data.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_asset_data` 表将 CARD asset 的全部展示字段展开为列。由 `pipeline/card_asset_data/` 写入。系列归属已拆分到 `card_set` 表，JOIN 主键即可获取。

DDL 由管线动态管理——字段随 CARD asset 版本变化自动新增列，不做删除和类型变更。

## 固定列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, FK → `version.id` | PG `version` 表 | 版本锚点 |
| `m_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |

> `set_id` 已拆分到 `card_set` 表。需要系列归属时 JOIN `card_set` ON `(version_id, dbf_id)`。

## 动态列

其余列来自 CARD asset 字段（`m_name`、`m_textInHand` 等），列名直接使用 dbf 字段名。PG 端为未引号小写（`m_name`、`m_textinhand`）。`m_ID` 是固定列，不在动态列范围内——它已在 `m_id` 列中。

每个字段的类型按清洗后的 CARD 记录中第一条的值推断：

| 值类型 | PG 类型 |
|--------|---------|
| Python `dict` | `locale_text` |
| Python `int` | `INTEGER` |
| Python `str` | `TEXT` |

## 约束

```sql
PRIMARY KEY (version_id, m_id)
FOREIGN KEY (version_id) REFERENCES version(id)
```

> `card_raw` FK 已废弃——hsdata 导入的历史版本不在 `card_raw` 中，FK 在恢复脚本中删除且不重建。

## 表分区

`card_asset_data` 当前为单表 ~515 万行（320 版本 × ~16K 卡，9.7GB）。重构为按 `version_id` LIST 分区，每个版本一个子表：

```sql
CREATE TABLE card_asset_data (...) PARTITION BY LIST (version_id);

-- 管线在写入前动态创建分区：
CREATE TABLE IF NOT EXISTS card_asset_data_v{version_id}
    PARTITION OF card_asset_data FOR VALUES IN ({version_id});
```

| 维度 | 分区前 | 分区后 |
|------|--------|--------|
| 故障隔离 | 一页坏了全表不可用 | 只影响一个版本 |
| 恢复速度 | 全表重建 ~25 分钟 | 单分区重建 ~2 秒 |
| 查询性能 | 全表扫描 | 自动分区裁剪，只扫目标分区 |
| 管线兼容 | — | `INSERT` 自动路由到对应分区；`ALTER TABLE ADD COLUMN` 在父表执行自动传播 |

已有查询无需改动——所有 JOIN 都带 `version_id` 过滤，PG 规划期自动裁剪无关分区。

### 跨版本 m_id 查询

查一张卡的历史变化（`WHERE m_id = 7`）不指定版本，会扫所有分区。需建独立索引避免逐分区全扫：

```sql
CREATE INDEX IF NOT EXISTS card_asset_data_m_id_idx ON card_asset_data (m_id);
```

> 该索引在父表创建自动应用于所有分区。每分区 ~16K 行，跨版本查询 ~320 次索引查找，< 10ms。

## 索引

| 索引 | 用途 |
|------|------|
| `card_asset_data_pkey` | PK `(version_id, m_id)` — 单版本精确查找 + 分区裁剪 |
| `card_asset_data_m_id_idx` | `m_id` — 跨版本历史查询 |
| `idx_card_asset_data_name_zhcn_trgm` | web 中文名称全文搜索 ILIKE |
| `idx_card_asset_data_name_enus_trgm` | web 英文名称全文搜索 ILIKE |

> 索引在管线 DDL 管理阶段独立创建（`CREATE INDEX IF NOT EXISTS`），不绑定 CREATE TABLE 路径。无论表是首次创建还是已存在，每次管线运行都会执行索引确保。

## DDL 管理

管线不维护静态 DDL 文件。`CREATE TABLE` 和后续 `ALTER TABLE ADD COLUMN` 由管线在运行时根据 dbf CARD asset 的实际字段自动生成。详细行为见 `specs/pipeline/card_asset_data/spec.md` 第 4 步。

## 消费者

| 模块 | 用途 |
|------|------|
| `card_tag` | FK 引用 |
| `card_text` | FK 引用 |
| `card_counterpart` | FK 引用 |
| `card_related` | FK 引用 |
| `card_snapshot` | 读取全部列构建 JSONB 快照 |
| `card_image` | 读取 m_id + m_noteMiniGuid + m_name 用于卡图渲染 |
| web 搜索 | FROM 基表，所有查询的入口；名称/趣闻等直接取列 |
| card_detail | 展示卡牌全部字段 |
