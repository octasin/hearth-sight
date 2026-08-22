# version_stats — 版本卡牌总数预计算

从 `card_asset_data` 聚合每个游戏版本的卡牌总数，写入 PG `version_stats` 表。

> **数据源禁令（用户裁决）**：统计只从活表聚合，**禁止用 card_snapshot
> 作数据源**——它是防蓝屏的备份本体，读操作也会产生页面写（hint bit 类
> 脏页），写落在唯一备份上即把 torn page 风险引到退路上；仅恢复管线可
> 访问（见 schema/pg/card_snapshot.md）。增量运行——仅计算 `card_asset_data` 中有、`version_stats` 中无的新版本数据，已有数据不动。

> **前置依赖**：PG `version` 表（版本检测 + 写 `pipeline_meta`）、`pipeline/card_asset_data/`（card_asset_data 表数据）

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `card_asset_data` 表 | PG `card_asset_data` | 聚合源数据 |
| `version_stats` 表 | PG `version_stats` | 查已有版本，确定增量范围 |
| PG `version` 表 | `SELECT version_name, core_hash FROM version ORDER BY id DESC LIMIT 1` | 版本检测 + 写 `pipeline_meta` 用 |

## 输出

PG `version_stats` 表 — 表结构见 `specs/schema/pg/version_stats.md`。

增量策略：`INSERT INTO ... SELECT ... WHERE version_id NOT IN (已存在版本)`，已有数据保留不动。

---

## 处理流程

### 1. 版本检测

从 `version` 表取最新 `version_name` + `core_hash`，查 `pipeline_meta WHERE table_name = 'version_stats'`：

- 无记录 → 首次运行，全量计算
- `version_name` + `core_hash` 匹配 → 已是最新，跳过
- 不匹配 → 增量计算（只算新版本）

### 2. 发现缺失版本

```sql
SELECT cad.version_id
FROM card_asset_data cad
WHERE cad.version_id NOT IN (
    SELECT version_id FROM version_stats
)
GROUP BY cad.version_id
ORDER BY cad.version_id;
```

用 `GROUP BY` 而非 `DISTINCT`——card_asset_data 按 version_id 分区，`GROUP BY` 对每个分区只取一行，避免跨分区排序。

若结果为空 → 无新版本需要处理，更新 meta 后退出。

### 3. 增量写入

```sql
INSERT INTO version_stats (version_id, card_count)
SELECT cad.version_id, COUNT(*)
FROM card_asset_data cad
WHERE cad.version_id IN (%s, %s, ...)
GROUP BY cad.version_id;
```

`%s` 列表为步骤 2 找到的缺失 version_id。

### 4. 版本元数据

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('version_stats', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET
    version_name = EXCLUDED.version_name,
    core_hash = EXCLUDED.core_hash,
    refreshed_at = now();
```

### 5. 验证

```sql
SELECT card_count
FROM version_stats
WHERE version_id = (SELECT MAX(id) FROM version);
```

- `card_count > 0` → 当前版本数据已写入，正常完成
- 无行 → fatal（当前版本 card_asset_data 不可能为空）

---

## 日志与错误处理

日志写入 `logs/pipeline/version_stats.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | PG 连接失败 / version 表为空 / 首次运行写入后表为空 |
| **error** | — |
| **warn** | 无缺失版本（跳过） |

## 管线位置

`version_stats` step 依赖 `card_asset_data` step 完成后的 PG 数据，在 `pipeline/main.py` 的 `STEPS` 中列为 `["version", "card_asset_data"]`。
