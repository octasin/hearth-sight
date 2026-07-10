# card_counterpart — 牌库等效

从 `dbf.unity3d` 的 COUNTERPART_CARDS asset 提取卡牌等效关系，写入 `card_counterpart` 表。

牌库等效的含义：多张卡是"同一张牌"的不同版本（如不同时期的树人、白银之手新兵），组牌时互相替代。原始数据形成等价类——簇内任意两张卡互相指向对方。

> **前置依赖**：
> - `infra/dbf/` — 从 dbf.unity3d 提取 asset
> - `pipeline/version/` — version 行必须已存在
> - `pipeline/card_raw/` — card_raw 表必须有同版本数据，用于孤儿检测

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| COUNTERPART_CARDS asset | `infra/dbf/` | `read_records("COUNTERPART_CARDS")` |
| `version_id` | PG `version` 表 | 取最新 `id` |
| 有效 `dbf_id` 集合 | PG `card_raw` 表 | `SELECT dbf_id FROM card_raw WHERE version_id = %s` |

## 输出 — card_counterpart 表

```sql
CREATE TABLE card_counterpart (
    version_id  INTEGER NOT NULL,
    src_dbf_id  INTEGER NOT NULL,
    tgt_dbf_id  INTEGER NOT NULL,
    PRIMARY KEY (version_id, src_dbf_id, tgt_dbf_id),
    FOREIGN KEY (version_id, src_dbf_id) REFERENCES card_raw(version_id, dbf_id)
);

CREATE INDEX idx_card_counterpart_rev ON card_counterpart (version_id, tgt_dbf_id);
```

| 字段 | 来源 | 说明 |
|------|------|------|
| `version_id` | FK → `version.id` | 所属版本 |
| `src_dbf_id` | `m_primaryCardId` | 源卡牌 DbfId |
| `tgt_dbf_id` | `m_deckEquivalentCardId` | 等效目标卡牌 DbfId |

**索引说明**：
- PK `(version_id, src_dbf_id, tgt_dbf_id)` — 查某张卡的等效关系
- `(version_id, tgt_dbf_id)` — 反向查询：哪些卡指向此卡（卡详情页高频）

**为什么 tgt_dbf_id 无 FK**：等价类跨版本稳定，目标卡可能不在当前版本的 card_raw 中（如已退环境的老 token）。src 侧已有 FK + 孤儿检测。

---

## 处理流程

### 1. 获取 version_id

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 2. 完整性验证

```sql
SELECT COUNT(*) FROM card_counterpart WHERE version_id = %s;
```

- 有数据 → 已完成，跳过
- 无数据 → 正常导入

### 3. 加载有效 dbf_id 集合

```sql
SELECT dbf_id FROM card_raw WHERE version_id = %s;
```

构建 `set[int]` 用于孤儿检测。card_raw 无数据 → fatal。

### 4. 解析 COUNTERPART_CARDS

调用 `dbf.read_records("COUNTERPART_CARDS")`。`dbf.is_error(records)` → fatal。

清洗：每条 record 提取 `m_primaryCardId` → `src_dbf_id`、`m_deckEquivalentCardId` → `tgt_dbf_id`。

孤儿检测：`m_primaryCardId` 不在有效 dbf_id 集合中 → 忽略该条，log error。

去重：同 `(src_dbf_id, tgt_dbf_id)` 出现多次 → 只保留一条。

> 原始数据形成等价类——多张卡互相指向。本管道不做等价类计算或反向边补全，原样存储 dbf 中的每条 record。等价类逻辑由消费者按需处理。

### 5. 批量写入

```python
conn = get_pg_connection()
try:
    execute_values(cur,
        "INSERT INTO card_counterpart (version_id, src_dbf_id, tgt_dbf_id) "
        "VALUES %s",
        rows)
    conn.commit()
except Exception:
    conn.rollback()
    raise
```

> 约 4300 行，单条 SQL 完成。

## 日志与错误处理

日志写入 `logs/pipeline/card_counterpart.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / COUNTERPART_CARDS asset 缺失 / card_raw 无同版本数据 / PG 连接失败 |
| **error** | 孤儿记录（`m_primaryCardId` 不在 card_raw 中） |

## 边界情况

- **某卡无等效卡**：该卡不产生任何行（正常，不 log）
- **重复运行**：card_counterpart 已有同版本数据 → 跳过
- **card_raw 被重建**：DELETE card_counterpart 行后重跑本管道
- **等价类边不完整**：不补边——消费者用无向图连通分量自行补全
