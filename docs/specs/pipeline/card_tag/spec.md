# card_tag — dbf 解析与导入

从 `dbf.unity3d` 的 CARD_TAG asset 提取 tag 数据，写入 `card_tag` 表。

> **前置依赖**：
> - `infra/dbf/` — 从 dbf.unity3d 提取 CARD_TAG asset
> - `pipeline/version/` — version 行必须已存在
> - `pipeline/card_asset_data/` — card_asset_data 表必须有同版本数据，用于孤儿检测

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| CARD_TAG asset | `infra/dbf/` | `read_records("CARD_TAG")` |
| `version_id` | PG `version` 表 | 取最新 `id` |
| 有效 `m_id` 集合 | PG `card_asset_data` 表 | `SELECT m_id FROM card_asset_data WHERE version_id = %s` |

## 输出 — card_tag 表

表结构见 `specs/schema/pg/card_tag.md`。

---

## 处理流程

### 1. 获取 version_id

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 2. 确保分区存在

```sql
CREATE TABLE IF NOT EXISTS card_tag_v{version_id}
    PARTITION OF card_tag FOR VALUES IN ({version_id});
```

`card_tag` 父表按 `version_id` LIST 分区（`PARTITION BY LIST (version_id)`），管线在写入前确保当前版本分区存在。

### 3. 完整性验证

```sql
SELECT COUNT(*) FROM card_tag WHERE version_id = %s;
```

- 有数据 → 已完成，跳过
- 无数据 → 正常导入

### 4. 加载有效 m_id 集合

```sql
SELECT m_id FROM card_asset_data WHERE version_id = %s;
```

构建 `set[int]` 用于孤儿检测。card_asset_data 无数据 → fatal（card_asset_data 管道未运行）。

### 5. 解析 CARD_TAG

调用 `dbf.read_records("CARD_TAG")`。`dbf.is_error(records)` → fatal（本管道唯一数据源，不可降级）。

清洗：每条 record 提取 `m_cardId`、`m_tagId`、`m_tagValue`、`m_isReferenceTag`、`m_isPowerKeywordTag`。保持原始类型——全部为整数或布尔值，无需转换。

**计算 value 和 ref_value**：经 `src/infra/tag_values.py::compute_tag_values`（全仓唯一规则定义，L1 转录 full_cs/EntityDef.cs:327-345；查询侧——SQL 消费端与 record 层——一律读列零现算，对账见 scripts/verify_card_tag_consistency.py，decision architecture/2026-08-23-tag-value-single-read-point）。

| is_reference | is_power_keyword | value | ref_value |
|---|---|---|---|
| FALSE | — | `m_tagValue` | NULL |
| TRUE | TRUE | `m_tagValue` | `m_tagValue` |
| TRUE | FALSE | 0 | `m_tagValue` |

value = `GetTag()` 等效值（纯引用时主 map 无此 key，返回 0）。
ref_value = `GetReferencedTag()` 等效值（只有引用 tag 才写入 referenced map）。
value = 0 无法区分"没有这个 tag"和"有这个 tag 值就是 0"——与游戏行为一致。

每行产出八元组：`(version_id, dbf_id, tag_id, origin_value, is_power_keyword, is_reference, value, ref_value)`。

孤儿检测：`m_cardId` 不在有效 dbf_id 集合中 → 忽略该条，log error。

### 6. 写入 PG

```python
conn = get_pg_connection()
try:
    execute_values(cur,
        "INSERT INTO card_tag (version_id, dbf_id, tag_id, origin_value, "
        "is_power_keyword, is_reference, value, ref_value) VALUES %s",
        card_tag_rows)
    conn.commit()
except Exception:
    conn.rollback()
    raise
```

> `execute_values` 批量写入 ~700 万行，单条 SQL 完成。

## 日志与错误处理

日志写入 `logs/pipeline/card_tag.log`。fatal 级别弹出 Windows toast 通知。非错误（重复运行跳过）仅写日志，不弹通知。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD_TAG asset 缺失 / card_asset_data 无同版本数据 / PG 连接失败 |
| **error** | 孤儿记录（`m_cardId` 不在 card_asset_data 中） |

## 边界情况

- **某卡无 tag**：该卡不产生任何 card_tag 行（正常，不 log）
- **重复运行**：card_tag 已有数据 → 跳过
- **card_asset_data 的数据晚于 card_tag**：如果 card_asset_data 被重建（DELETE + 重导），card_tag 的 FK 会断链。此时的修复方式：DELETE card_tag 行后重跑本管道
