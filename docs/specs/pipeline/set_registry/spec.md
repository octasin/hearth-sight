# set_registry — 系列定义提取管道

从游戏数据源提取系列元数据，写入 PG `set_registry` 表。自动字段每次全量覆盖；`is_wild` / `is_standard` 由编辑器管理，管道不碰。

`name` 不存此表——消费端从 `tag_enum`（`s_cardSetNames`）查。

> **前置依赖**：`pipeline/version/`、`pipeline/full_cs/`、`infra/enum_extractor/`

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| PG `version` | `version` 表 | 版本检测 + 写 `pipeline_meta` |
| PG `set_registry` | `set_registry` 表 | 查已有 set_id，决定 INSERT vs UPDATE |
| `dbf.unity3d` | `infra/dbf/` | CARD_SET asset + EventMap asset |
| DLL 枚举 | `infra/enum_extractor/` | `enum_extractor.extract("TAG_CARD_SET")` |

## 输出

PG `set_registry` 表 — 表结构见 `specs/schema/pg/set_registry.md`。

增量策略：INSERT … ON CONFLICT DO UPDATE。新 set → 写入全量列。已有 set → UPDATE 自动列，不碰 `is_wild` / `is_standard`。

---

## 处理流程

### 1. 版本检测

从 `version` 表取最新 `version_name` + `core_hash`，查 `pipeline_meta WHERE table_name = 'set_registry'`：
- 匹配 → 跳过退出
- 不匹配或无记录 → 继续

### 2. 查已有 set_id

```sql
SELECT set_id FROM set_registry;
```

得到已有 set 集合，用于判断 INSERT vs UPDATE。无记录 → 空。

### 3. 提取 CARD_SET

`dbf.read_records("CARD_SET")`。`dbf.is_error` → fatal。

### 4. 提取 EventMap

`dbf.read_event_map()`。`is_error` → error，所有 `standard_event` 为空。

### 5. 提取 TAG_CARD_SET 枚举

`enum_extractor.extract("TAG_CARD_SET")` → `{set_id: "ENUM_NAME"}`。`is_error` → fatal。

### 6. 构建并写入

对每条 CARD_SET 记录按 `m_ID` 升序，执行 UPSERT：

```sql
INSERT INTO set_registry (set_id, enum_name, release_order,
    is_collectible, is_expansion, craftable_when_wild,
    set_filter_event, standard_event)
VALUES (%s, ...)
ON CONFLICT (set_id) DO UPDATE SET
    enum_name = EXCLUDED.enum_name,
    release_order = EXCLUDED.release_order,
    is_collectible = EXCLUDED.is_collectible,
    is_expansion = EXCLUDED.is_expansion,
    craftable_when_wild = EXCLUDED.craftable_when_wild,
    set_filter_event = EXCLUDED.set_filter_event,
    standard_event = EXCLUDED.standard_event;
```

`is_wild` / `is_standard` 不在语句中——INSERT 时走 DEFAULT false，UPDATE 时不碰。编辑器独立管理这两列。

### 7. 版本元数据

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('set_registry', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET ...
```

---

## 日志与错误处理

日志写入 `logs/pipeline/set_registry.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD_SET asset 缺失 / `enum_extractor.extract("TAG_CARD_SET")` 失败 / PG 连接失败 |
| **error** | EventMap asset 缺失 |
