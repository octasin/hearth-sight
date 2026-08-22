# card_tag — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_tag.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_tag` 表存储卡牌的 tag 键值对。由 `pipeline/card_tag/` 写入，是搜索筛选的主要数据源。

## DDL

```sql
CREATE TABLE card_tag (
    version_id       INTEGER NOT NULL,
    dbf_id           INTEGER NOT NULL,
    tag_id           INTEGER NOT NULL,
    origin_value     INTEGER NOT NULL,
    is_power_keyword BOOLEAN NOT NULL DEFAULT FALSE,
    is_reference     BOOLEAN NOT NULL DEFAULT FALSE,
    value            INTEGER NOT NULL,
    ref_value        INTEGER,
    PRIMARY KEY (version_id, dbf_id, tag_id),
    FOREIGN KEY (version_id, dbf_id) REFERENCES card_asset_data(version_id, m_id)
) PARTITION BY LIST (version_id);

CREATE INDEX idx_card_tag_v_t ON card_tag (version_id, tag_id);
CREATE INDEX idx_card_tag_v_t_v ON card_tag (version_id, tag_id, value);
```

分区由管线在写入前动态创建：

```sql
CREATE TABLE IF NOT EXISTS card_tag_v{version_id}
    PARTITION OF card_tag FOR VALUES IN ({version_id});
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `tag_id` | `INTEGER` | NOT NULL, PK | CARD_TAG.`m_tagId` | tag 标识，对应 `tag_registry.toml` 的 tag ID |
| `origin_value` | `INTEGER` | NOT NULL | CARD_TAG.`m_tagValue` | dbf 原始值，未做任何语义转换 |
| `is_power_keyword` | `BOOLEAN` | NOT NULL DEFAULT FALSE | CARD_TAG.`m_isPowerKeywordTag` | dbf 原始标志位 |
| `is_reference` | `BOOLEAN` | NOT NULL DEFAULT FALSE | CARD_TAG.`m_isReferenceTag` | dbf 原始标志位 |
| `value` | `INTEGER` | NOT NULL | 管线计算 | `GetTag()` 等效值：`r=1,pk=0` → 0，其余 → `origin_value` |
| `ref_value` | `INTEGER` | NULL | 管线计算 | `GetReferencedTag()` 等效值：`r=1` → `origin_value`，否则 NULL |

### 列选择准则

GetTag 语义消费（搜索 / 渲染 / change_card.json）读 `value` / `ref_value`；
标注与审计语境（tag_cards 挂卡筛选与瀑布流 [num]、tag_registry 值校验、
src/run/inspect.py）读 `origin_value` / 三列并查——瀑布流 [num] 显原始值是设计：
pk/r badge 已承载 map 归属，数字层保持 dbf 裸值（裁决与完整论证见
decisions/implemented/architecture/2026-07-22-card-tag-value-refvalue-split.md）。

### value / ref_value 计算规则

直接翻译 C# `EntityDef.LoadTagFromDBF_SetTags` 的逻辑：

| is_reference | is_power_keyword | value | ref_value | 对应游戏语义 |
|---|---|---|---|---|
| FALSE | — | `origin_value` | NULL | 普通 tag：只写主 map |
| TRUE | TRUE | `origin_value` | `origin_value` | Power keyword：两 map 各写一份 |
| TRUE | FALSE | 0 | `origin_value` | 纯引用：只写 referenced map，主 map 无此 key |

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_tag_v_t` | web 搜索按 tag_id 筛选所有持有该 tag 的卡 |
| `idx_card_tag_v_t_v` | web 搜索按 tag_id + value 精确筛选（如 `费用:5`） |
| `idx_card_tag_dbf_id` | `dbf_id` — 跨版本历史查询（单卡变更时间线） |

## 迁移（从旧 schema）

```sql
-- 重命名 + 加列
ALTER TABLE card_tag RENAME COLUMN tag_value TO origin_value;
ALTER TABLE card_tag ADD COLUMN value INT;
ALTER TABLE card_tag ADD COLUMN ref_value INT;

-- 填充值
UPDATE card_tag SET
  value = CASE WHEN is_reference AND NOT is_power_keyword THEN 0 ELSE origin_value END,
  ref_value = CASE WHEN is_reference THEN origin_value ELSE NULL END;

-- 加 NOT NULL 约束（value 永不为 NULL）
ALTER TABLE card_tag ALTER COLUMN value SET NOT NULL;

-- 重建索引
DROP INDEX IF EXISTS idx_card_tag_v_t_v;
CREATE INDEX idx_card_tag_v_t_v ON card_tag (version_id, tag_id, value);
```

## 消费者

| 模块 | 查询列 | 用途 |
|------|--------|------|
| `tag_registry` 管道 | `value` | card_count 统计 + 值校验 |
| `card_snapshot` 管道 | `dbf_id`, `tag_id`, `value` | 构建 JSONB 快照的 tags 段 |
| web 搜索 | `value` | 所有 tag 字段的筛选（`费用:>5`、`职业:法师` 等） |
| tag 编辑器卡牌分布 | `value`, `ref_value` | 瀑布流值筛选 |
