# card_snapshot — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_snapshot.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_snapshot` 表存储每张卡牌在每个版本的完整快照——card_asset_data + card_set + card_tag + card_text 四表数据合入单行 JSONB。由 `pipeline/card_snapshot/` 写入，是这四个表的互为备份档案。
除了通过card snapshot恢复前三个表以外，不应该访问这个表获取数据，以免读写中发生问题导致表发生损坏。

**禁令的一手理由（用户 2026-08-22）**：本表是防蓝屏措施本体——备份要尽可能降低蓝屏伤害面；而读操作也会产生页面写（hint bit 类脏页），把写引入唯一备份等于把 torn page 风险引到退路上。故只许恢复管线访问，任何"顺手拿它当数据源"都违反存在理由。
**无 FK 是设计而非疏漏（2026-07-25 定案）**：备份表故意与源表解耦——源表
损坏时 FK 反而会阻止恢复（无法 INSERT 引用不存在的行）。备份/档案表一律
不设 FK 到源表。

## DDL

```sql
CREATE TABLE card_snapshot (
    version_id   INTEGER NOT NULL,
    m_id         INTEGER NOT NULL,
    data         JSONB NOT NULL,
    PRIMARY KEY (version_id, m_id)
) PARTITION BY LIST (version_id);

-- 每版本动态创建分区：
CREATE TABLE IF NOT EXISTS card_snapshot_v{version_id}
    PARTITION OF card_snapshot FOR VALUES IN ({version_id});
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `m_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `data` | `JSONB` | NOT NULL | 管线构建 | 三表数据合一的完整快照 |

## data JSONB 结构

```json
{
  "card": {
    "m_name": {"enUS": "...", "zhCN": "..."},
    "m_textInHand": {"enUS": "...", "zhCN": "..."},
    ...
  },
  "tags": {"185": 4, "199": 1, ...},
  "text": {
    "text_builder_type": 0,
    "raw_text": {"enUS": "...", "zhCN": "..."},
    "html_text": {"enUS": "...", "zhCN": "..."},
    "plain_text": {"enUS": "...", "zhCN": "..."},
    "export_text": {"enUS": "...", "zhCN": "..."}
  },
  "set_id": 2
}
```

| 键 | 来源表 | 说明 |
|----|--------|------|
| `card` | `card_asset_data` | 全部展示字段（`version_id` 除外）。locale_text 列展开为 `{locale: text}` 对象，标量列保持原值。NULL 值省略 |
| `tags` | `card_tag` | `{tag_id_str: value}`，只存主值。`is_power_keyword` / `is_reference` / `ref_value` 不在快照中（恢复时默认 false/null） |
| `text` | `card_text` | 四种渲染文本 × 14 locale。无 card_text 数据的卡牌此键为 null |
| `set_id` | `card_set` | 系列归属 ID，无归属时为 null |

### card 段

取 `card_asset_data` 的全部列（`version_id` 除外），locale_text 复合类型转为 `{locale: text}` dict，其他类型保持原值。NULL 值省略。`set_id` 不在此段——它来自 `card_set` 表，作为顶层 `set_id` 键存储。

### set_id 键

`card_set` 表中 `(version_id, dbf_id)` 对应的 `set_id`。无归属时为 null。不为每个 card 单独存储时，此键不存在（向后兼容旧快照）。

### tags 段

从 `card_tag` 读取 `(tag_id, value)` 对，按 dbf_id 分组。key 为 tag_id 的字符串形式，value 为 int。此快照不存 `is_power_keyword` / `is_reference` / `ref_value`——恢复时这些列填默认值（FALSE / NULL）。

### text 段

从 `card_text` 读取一行，取 `text_builder_type` + 四个 locale_text 列。locale_text 转为 `{locale: text}` dict。若某卡无 card_text 行（极少数 builder type 无匹配渲染器），此键为 null。

## 表分区

按 `version_id` LIST 分区，每个版本一个子表。分区由管线在写入前动态创建（`CREATE TABLE IF NOT EXISTS ... PARTITION OF`）。

| 维度 | 说明 |
|------|------|
| 故障隔离 | 单分区损坏不影响其他版本 |
| 恢复 | `recover.py` 双向恢复：snapshot → 三表 / 三表 → snapshot |
| 管线兼容 | `INSERT` 自动路由到对应分区，SQL 无需改动 |

## 索引

仅 PK `(version_id, m_id)`。card_snapshot 不被直接查询——它是档案表，只在恢复时整版本读取。

## 消费者

| 模块 | 用途 |
|------|------|
| `pipeline/card_snapshot/` | 每版本管线完成后自动重建对应版本的 snapshot |
| `recover.py` | 互为备份恢复：三表数据丢失时从 snapshot 还原 |
| `pipeline/card_image/` | 顺序锁——确保快照在卡图渲染前完成 |
| `pipeline/card_snapshot/` | 每版本管线完成后自动重建对应版本的 snapshot |

## 与 card_raw 的关系

`card_raw` 退化为纯 dbf 存档（仅 v319-v320 的原始 CARD asset），`card_snapshot` 取代其"自包含档案"角色——覆盖全部 320 版本，且包含 card_asset_data/card_tag/card_text 的完整数据。两者可共存：card_raw 保留 dbf 原始记录，card_snapshot 提供三表一体化备份。
