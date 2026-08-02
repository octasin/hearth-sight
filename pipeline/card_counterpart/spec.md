# card_counterpart — 牌库等效

从 `dbf.unity3d` 的 COUNTERPART_CARDS asset 提取卡牌等效关系，写入 `card_counterpart` 表。

牌库等效的含义：多张卡是"同一张牌"的不同版本（如不同时期的树人、白银之手新兵），组牌时互相替代。原始数据形成等价类——簇内任意两张卡互相指向对方。

> **前置依赖**：
> - `infra/dbf/` — 从 dbf.unity3d 提取 asset
> - `pipeline/version/` — version 行必须已存在
> - `pipeline/card_asset_data/` — card_asset_data 表必须有同版本数据，用于孤儿检测

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| COUNTERPART_CARDS asset | `infra/dbf/` | `read_records("COUNTERPART_CARDS")` |
| `version_name` + `core_hash` | PG `version` 表 | 写 `pipeline_meta` 用 |
| 有效 `dbf_id` 集合 | PG `card_asset_data` 表 | `SELECT m_id FROM card_asset_data WHERE version_id = %s` |

## 输出 — card_counterpart 表

表结构见 `specs/schema/pg/card_counterpart.md`。

每轮运行策略：先查 `pipeline_meta` 判重——若 `version_name` + `core_hash` 匹配则跳过；否则 `TRUNCATE` + `INSERT` 全量覆盖，写入后更新 `pipeline_meta`。

---

## 处理流程

### 1. 获取版本信息

```sql
SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 2. 版本检测

查 `pipeline_meta WHERE table_name = 'card_counterpart'`：

- 无记录 → 首次运行，继续
- `version_name` + `core_hash` 匹配 → 已是最新，跳过
- 不匹配 → 数据过期，继续

### 3. 加载有效 dbf_id 集合

```sql
SELECT m_id FROM card_asset_data WHERE version_id = %s;
```

构建 `set[int]` 用于孤儿检测。card_asset_data 无数据 → fatal。

### 4. 解析 COUNTERPART_CARDS

调用 `dbf.read_records("COUNTERPART_CARDS")`。`dbf.is_error(records)` → fatal。

清洗：每条 record 提取 `m_primaryCardId` → `src_dbf_id`、`m_deckEquivalentCardId` → `tgt_dbf_id`。

孤儿检测：`m_primaryCardId` 不在有效 dbf_id 集合中 → 忽略该条，log error。

去重：同 `(src_dbf_id, tgt_dbf_id)` 出现多次 → 只保留一条。

> 原始数据形成等价类——多张卡互相指向。本管道不做等价类计算或反向边补全，原样存储 dbf 中的每条 record。等价类逻辑由消费者按需处理。

### 5. 批量写入

```sql
BEGIN;
TRUNCATE card_counterpart;
INSERT INTO card_counterpart (src_dbf_id, tgt_dbf_id)
VALUES (...), (...), ...;
COMMIT;
```

### 6. 版本元数据

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('card_counterpart', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET
    version_name = EXCLUDED.version_name,
    core_hash = EXCLUDED.core_hash,
    refreshed_at = now();
```

## 日志与错误处理

日志写入 `logs/pipeline/card_counterpart.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / COUNTERPART_CARDS asset 缺失 / card_asset_data 无同版本数据 / PG 连接失败 |
| **error** | 孤儿记录（`m_primaryCardId` 不在 card_asset_data 中） |

## 边界情况

- **某卡无等效卡**：该卡不产生任何行（正常，不 log）
- **card_asset_data 被重建**：重跑本管道即可，TRUNCATE 自动清空旧数据
- **等价类边不完整**：不补边——消费者用无向图连通分量自行补全
