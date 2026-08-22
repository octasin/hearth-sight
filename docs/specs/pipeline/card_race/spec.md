# card_race — 种族定义导入

从 `CARD_RACE` dbf asset 提取种族定义（race_id → tag_id 映射 + 排序），写入 PG `card_race` 表。种族名翻译统一走 `tag_enum WHERE enum_class='TAG_RACE' AND variant='s_raceNames'`，本表不再存储名称。每次管道运行时 TRUNCATE + 全量重写。

> **前置依赖**：`infra/dbf/`、PG `version` 表（版本检测 + 写 `pipeline_meta`）、`pipeline/full_cs/`（EntityBase.cs 取 sort_order）

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| CARD_RACE asset | `infra/dbf/` | `dbf.read_records("CARD_RACE")`，字段结构见 `knowledge/game/dbf-exports/CARD_RACE.json` |
| Assembly-CSharp.dll | `artifacts/full_cs/`（full_cs 管线产物） | ilspycmd 反编译产出 → `EntityBase.cs`（取 `SortRaceList()` 硬编码数组） + `TAG_RACE.cs`（取枚举值映射）。失败降级：所有 `sort_order = -1` |
| PG `version` 表 | `SELECT version_name, core_hash FROM version ORDER BY id DESC LIMIT 1` | 版本检测 + 写 `pipeline_meta` 用 |

## 输出

PG `card_race` 表 — 表结构见 `specs/schema/pg/card_race.md`。

每轮运行策略：`DROP TABLE IF EXISTS` + `CREATE TABLE` + `INSERT` 全量覆盖，`pipeline_meta` 版本追踪。

---

## 处理流程

### 1. 版本检测

从 `version` 表取最新 `version_name` + `core_hash`，查 `pipeline_meta WHERE table_name = 'card_race'`：

- 无记录 → 首次运行，继续
- `version_name` + `core_hash` 匹配 → 已是最新，跳过
- 不匹配 → 数据过期，继续

### 2. 读取 CARD_RACE

调用 `dbf.read_records("CARD_RACE")`。`dbf.is_error(records)` → fatal。

过滤：`m_isRaceTagId != 0` 的条目保留，`= 0` 的跳过（TAG_NOT_SET 语义）。

### 3. 抽取种族排序（full_cs → sort_order）

从 `artifacts/full_cs/EntityBase.cs` 的 `SortRaceList()` 方法中抽取硬编码的 TAG_RACE 数组顺序。

**抽取规则**：匹配 `TAG_RACE[] ... = new TAG_RACE[N] { TAG_RACE.XXX, ... };` 数组初始化器，取枚举名列表，查 `TAG_RACE.cs` 映射到 `race_id`。

**失败处理**：
- `EntityBase.cs` 不存在 → error，所有 race 的 `sort_order` 保持 `-1`
- 未匹配到数组格式 → error，同上
- **多处匹配 → error**（`re.finditer` 计数 > 1）：全量反编译中唯一出现系人工
  确认，代码硬防御不猜哪个对（2026-07-14 定案）
- 抽取到的枚举名在 `TAG_RACE.cs` 中找不到 → warn，该条目 `sort_order = -1`

### 4. 写入

```sql
BEGIN;
TRUNCATE card_race;
INSERT INTO card_race (race_id, tag_id, sort_order)
VALUES (...), (...), ...;
COMMIT;
```

### 5. 版本元数据

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('card_race', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET
    version_name = EXCLUDED.version_name,
    core_hash = EXCLUDED.core_hash,
    refreshed_at = now();
```

### 6. 验证

```sql
SELECT COUNT(*) FROM card_race;
```

- `count > 0` → 正常完成
- `count = 0` → fatal（CARD_RACE 预期 ~40 条，不可能为空）

---

## 日志与错误处理

日志写入 `logs/pipeline/card_race.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | `dbf.read_records("CARD_RACE")` 失败 / 写入后 card_race 表为空 / PG 连接失败 |
| **error** | `EntityBase.cs` sort_order 抽取失败（降级：所有 `sort_order = -1`） |
| **warn** | 抽取到的 TAG_RACE 枚举名在 `TAG_RACE.cs` 中找不到 |

## 管线位置

`card_race` step 依赖 PG `version` 表（版本检测 + 写 `pipeline_meta`），在 `pipeline/main.py` 的 `STEPS` 中列为 `["version"]`。
