# card_tag — dbf 解析与导入

从 `dbf.unity3d` 的 CARD_TAG asset 提取 tag 数据，写入 `card_tag` 表。

> **前置依赖**：
> - `infra/dbf/` — 从 dbf.unity3d 提取 CARD_TAG asset
> - `assets/version/` — version 行必须已存在
> - `assets/card_raw/` — card_raw 表必须有同版本数据，用于孤儿检测

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| CARD_TAG asset | `infra/dbf/` | `read_records("CARD_TAG")` |
| `version_id` | PG `version` 表 | 取最新 `id` |
| 有效 `dbf_id` 集合 | PG `card_raw` 表 | `SELECT dbf_id FROM card_raw WHERE version_id = %s` |

## 输出 — card_tag 表

```sql
CREATE TABLE card_tag (
    version_id       INTEGER NOT NULL,
    dbf_id           INTEGER NOT NULL,
    tag_id           INTEGER NOT NULL,
    tag_value        INTEGER NOT NULL,
    is_power_keyword BOOLEAN NOT NULL DEFAULT FALSE,
    is_reference     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (version_id, dbf_id, tag_id),
    FOREIGN KEY (version_id, dbf_id) REFERENCES card_raw(version_id, dbf_id)
);

CREATE INDEX idx_card_tag_v_t ON card_tag (version_id, tag_id);
CREATE INDEX idx_card_tag_v_t_v ON card_tag (version_id, tag_id, tag_value);
```

| 字段 | 来源 | 说明 |
|------|------|------|
| `version_id` | FK → `version.id` | 所属版本 |
| `dbf_id` | CARD_TAG.`m_cardId` | 卡牌 DbfId |
| `tag_id` | CARD_TAG.`m_tagId` | tag 枚举 ID |
| `tag_value` | CARD_TAG.`m_tagValue` | tag 值（整数） |
| `is_power_keyword` | CARD_TAG.`m_isPowerKeywordTag` | 不存在时默认 FALSE |
| `is_reference` | CARD_TAG.`m_isReferenceTag` | 不存在时默认 FALSE |

**索引说明**：
- PK `(version_id, dbf_id, tag_id)` — 查某张卡的全部 tag，version 前缀匹配绝大多数查询
- `(version_id, tag_id)` — tag 分布统计（`GROUP BY tag_id`）
- `(version_id, tag_id, tag_value)` — tag 值过滤（`WHERE tag_id = T AND tag_value = V`）

tags 不再是 JSONB 内嵌的 TOAST 压缩数据。每条 tag 一个 INTEGER 行，纯 btree 索引覆盖所有查询模式，无 TOAST / pglz 损坏风险。

---

## 处理流程

### 1. 获取 version_id

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 2. 完整性验证

```sql
SELECT COUNT(*) FROM card_tag WHERE version_id = %s;
```

- 有数据 → 已完成，跳过
- 无数据 → 正常导入

### 3. 加载有效 dbf_id 集合

```sql
SELECT dbf_id FROM card_raw WHERE version_id = %s;
```

构建 `set[int]` 用于孤儿检测。card_raw 无数据 → fatal（card_raw 管道未运行）。

### 4. 解析 CARD_TAG

调用 `dbf.read_records("CARD_TAG")`。`dbf.is_error(records)` → fatal（本管道唯一数据源，不可降级）。

清洗：每条 record 提取 `m_cardId`、`m_tagId`、`m_tagValue`、`m_isReferenceTag`、`m_isPowerKeywordTag`。保持原始类型——全部为整数或布尔值，无需转换。

孤儿检测：`m_cardId` 不在有效 dbf_id 集合中 → 忽略该条，log error。

### 5. 写入 PG

```python
conn = get_pg_connection()
try:
    execute_values(cur,
        "INSERT INTO card_tag (version_id, dbf_id, tag_id, tag_value, "
        "is_power_keyword, is_reference) VALUES %s",
        card_tag_rows)
    conn.commit()
except Exception:
    conn.rollback()
    raise
```

> `execute_values` 批量写入 ~700 万行，单条 SQL 完成。

## 日志与错误处理

日志写入 `store/logs/assets/card_tag.log`。fatal 级别弹出 Windows toast 通知。非错误（重复运行跳过）仅写日志，不弹通知。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD_TAG asset 缺失 / card_raw 无同版本数据 / PG 连接失败 |
| **error** | 孤儿记录（`m_cardId` 不在 card_raw 中） |

## 边界情况

- **某卡无 tag**：该卡不产生任何 card_tag 行（正常，不 log）
- **重复运行**：card_tag 已有数据 → 跳过
- **card_raw 的数据晚于 card_tag**：如果 card_raw 被重建（DELETE + 重导），card_tag 的 FK 会断链。此时的修复方式：DELETE card_tag 行后重跑本管道
