# tag_version_count — 版本趋势预计算

从 `card_tag` 聚合每个 tag 在每个游戏版本的出现次数，写入 PG `tag_version_count` 表。增量运行——仅计算 `card_tag` 中有、`tag_version_count` 中无的新版本数据，已有数据不动。

> **前置依赖**：PG `version` 表（版本检测 + 写 `pipeline_meta`）、`pipeline/card_tag/`（card_tag 表数据）

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `card_tag` 表 | PG `card_tag` | 聚合源数据 |
| `tag_version_count` 表 | PG `tag_version_count` | 查已有版本，确定增量范围 |
| PG `version` 表 | `SELECT version_name, core_hash FROM version ORDER BY id DESC LIMIT 1` | 版本检测 + 写 `pipeline_meta` 用 |

## 输出

PG `tag_version_count` 表 — 表结构见 `specs/schema/pg/tag_version_count.md`。

增量策略：`INSERT INTO ... SELECT ... WHERE version_id NOT IN (已存在版本)`，已有数据保留不动。

---

## 处理流程

### 1. 版本检测

从 `version` 表取最新 `version_name` + `core_hash`，查 `pipeline_meta WHERE table_name = 'tag_version_count'`：

- 无记录 → 首次运行，全量计算
- `version_name` + `core_hash` 匹配 → 已是最新，跳过
- 不匹配 → 增量计算（只算新版本）

### 2. 发现缺失版本

```sql
SELECT DISTINCT ct.version_id
FROM card_tag ct
WHERE ct.version_id NOT IN (
    SELECT version_id FROM tag_version_count
);
```

若结果为空 → 无新版本需要处理，更新 meta 后退出。

### 3. 增量写入

```sql
INSERT INTO tag_version_count (tag_id, version_id, card_count, non_zero_count, eq1_count, distinct_count)
SELECT ct.tag_id, ct.version_id,
       COUNT(*),
       COUNT(*) FILTER (WHERE ct.origin_value != 0),
       COUNT(*) FILTER (WHERE ct.origin_value = 1),
       COUNT(DISTINCT ct.origin_value)
FROM card_tag ct
WHERE ct.version_id IN (%s, %s, ...)
GROUP BY ct.tag_id, ct.version_id;
```

`%s` 列表为步骤 2 找到的缺失 version_id。首次运行时无 WHERE 条件，全量插入。

### 4. 版本元数据

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('tag_version_count', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET
    version_name = EXCLUDED.version_name,
    core_hash = EXCLUDED.core_hash,
    refreshed_at = now();
```

### 5. 验证

```sql
SELECT COUNT(*)
FROM tag_version_count
WHERE version_id = (SELECT MAX(id) FROM version);
```

- `count > 0` → 当前版本数据已写入，正常完成
- `count = 0` → fatal（当前版本 card_tag 不可能为空，应检查上一步是否正确执行）

---

## 日志与错误处理

日志写入 `logs/pipeline/tag_version_count.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | PG 连接失败 / 首次运行写入后表为空 / card_tag 表不存在 |
| **error** | — |
| **warn** | 无缺失版本（跳过） |

## 管线位置

`tag_version_count` step 依赖 `card_tag` step 完成后的 PG 数据，在 `pipeline/main.py` 的 `STEPS` 中列为 `["card_tag"]`。
