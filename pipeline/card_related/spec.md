# card_related — 卡牌关联

从 `dbf.unity3d` 的 RELATED_CARDS asset 提取卡牌关联关系，写入 `card_related` 表。

卡牌关联的含义：一张卡与其他卡牌的衍生/召唤/变形等关系（如法术与其生成的 token）。有向关系——A 衍生 B 不意味着 B 衍生 A。

> **前置依赖**：
> - `infra/dbf/` — 从 dbf.unity3d 提取 asset
> - `pipeline/version/` — version 行必须已存在
> - `pipeline/card_raw/` — card_raw 表必须有同版本数据，用于孤儿检测

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| RELATED_CARDS asset | `infra/dbf/` | `read_records("RELATED_CARDS")` |
| `version_id` | PG `version` 表 | 取最新 `id` |
| 有效 `dbf_id` 集合 | PG `card_raw` 表 | `SELECT dbf_id FROM card_raw WHERE version_id = %s` |

## 输出 — card_related 表

```sql
CREATE TABLE card_related (
    version_id  INTEGER NOT NULL,
    src_dbf_id  INTEGER NOT NULL,
    tgt_dbf_id  INTEGER NOT NULL,
    PRIMARY KEY (version_id, src_dbf_id, tgt_dbf_id),
    FOREIGN KEY (version_id, src_dbf_id) REFERENCES card_raw(version_id, dbf_id)
);

CREATE INDEX idx_card_related_rev ON card_related (version_id, tgt_dbf_id);
```

| 字段 | 来源 | 说明 |
|------|------|------|
| `version_id` | FK → `version.id` | 所属版本 |
| `src_dbf_id` | `m_cardId` | 源卡牌 DbfId |
| `tgt_dbf_id` | `m_relatedCardDatabaseId` | 关联目标卡牌 DbfId |

**索引说明**：
- PK `(version_id, src_dbf_id, tgt_dbf_id)` — 查某张卡的关联关系
- `(version_id, tgt_dbf_id)` — 反向查询：哪些卡指向此卡

---

## 处理流程

### 1. 获取 version_id

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 2. 完整性验证

```sql
SELECT COUNT(*) FROM card_related WHERE version_id = %s;
```

- 有数据 → 已完成，跳过
- 无数据 → 正常导入

### 3. 加载有效 dbf_id 集合

```sql
SELECT dbf_id FROM card_raw WHERE version_id = %s;
```

构建 `set[int]` 用于孤儿检测。card_raw 无数据 → fatal。

### 4. 解析 RELATED_CARDS

调用 `dbf.read_records("RELATED_CARDS")`。`dbf.is_error(records)` → fatal。

清洗：每条 record 提取 `m_cardId` → `src_dbf_id`、`m_relatedCardDatabaseId` → `tgt_dbf_id`。

孤儿检测：`m_cardId` 不在有效 dbf_id 集合中 → 忽略该条，log error。

去重：同 `(src_dbf_id, tgt_dbf_id)` 出现多次 → 只保留一条。

### 5. 批量写入

```python
conn = get_pg_connection()
try:
    execute_values(cur,
        "INSERT INTO card_related (version_id, src_dbf_id, tgt_dbf_id) "
        "VALUES %s",
        rows)
    conn.commit()
except Exception:
    conn.rollback()
    raise
```

> 约 3200 行，单条 SQL 完成。

## 日志与错误处理

日志写入 `logs/pipeline/card_related.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / RELATED_CARDS asset 缺失 / card_raw 无同版本数据 / PG 连接失败 |
| **error** | 孤儿记录（`m_cardId` 不在 card_raw 中） |

## 边界情况

- **某卡无关联**：该卡不产生任何行（正常，不 log）
- **重复运行**：card_related 已有同版本数据 → 跳过
- **card_raw 被重建**：DELETE card_related 行后重跑本管道
