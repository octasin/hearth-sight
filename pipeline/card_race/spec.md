# card_race — 种族定义导入

从 `CARD_RACE` dbf asset 提取种族定义，走 TAG_RACE 枚举 → game_strings → GLOBAL.txt 链翻译名称后写入 PG `card_race` 表。每次管道运行时 TRUNCATE + 全量重写。

> **前置依赖**：`infra/dbf/`、`infra/enum_extractor/`、`infra/game_strings/`、`infra/strings/`、PG `version` 表（仅写 `pipeline_meta` 用）

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| CARD_RACE asset | `infra/dbf/` | `dbf.read_records("CARD_RACE")`，字段结构见 `knowledge/game/dbf-exports/CARD_RACE.json` |
| TAG_RACE 枚举 | `infra/enum_extractor/` | `enum_extractor.extract("TAG_RACE")`，产出 `{race_id: enum_name}` |
| `s_raceNames` 映射 | `infra/game_strings/` | `game_strings.load_map("s_raceNames")`，产出 `{enum_name: GLOBAL_KEY}` |
| `Strings/<locale>/GLOBAL.txt` × 14 | `infra/strings/` 的 `strings.load(locale, "GLOBAL")` | 翻译 GLOBAL_KEY → 本地化文本 |
| PG `version` 表 | `SELECT version_name, core_hash FROM version ORDER BY id DESC LIMIT 1` | 写 `pipeline_meta` 用 |

## 输出

PG `card_race` 表 — 表结构见 `specs/schema/pg/card_race.md`。

每轮运行策略：`TRUNCATE` + `INSERT` 全量覆盖，不做版本检测。

---

## 处理流程

### 1. 读取 CARD_RACE

调用 `dbf.read_records("CARD_RACE")`。`dbf.is_error(records)` → fatal。

过滤：`m_isRaceTagId != 0` 的条目保留，`= 0` 的跳过（TAG_NOT_SET 语义）。

数据量预期：~40 条（46 条中剔除 ~6 条占位符）。

### 2. 提取 TAG_RACE 枚举

调用 `enum_extractor.extract("TAG_RACE")`。`enum_extractor.is_error(result)` → error（降级：enum_name = 空字符串，与 GLOBAL_KEY 兜底链配合）。

产出 `{race_id: enum_name}` 字典（如 `{23: "PIRATE"}`）。

### 3. 加载 s_raceNames 映射

调用 `game_strings.load_map("s_raceNames")`。`game_strings.is_error(result)` → error（降级：game_strings 不可用时全部走规律构造）。

产出 `{enum_name: GLOBAL_KEY}` 字典（如 `{"PIRATE": "GLOBAL_RACE_PIRATE"}`）。

### 4. 加载 14 locale GLOBAL.txt

同 keyword_text Step 2——对 14 个 locale 逐个调用 `strings.load(locale, "GLOBAL")`。单个 locale 失败 → error，该 locale 所有翻译值降级为 GLOBAL_KEY 原文，其余 locale 继续。

### 5. 构建 locale_text

对每条 CARD_RACE record（`m_isRaceTagId != 0`）：

| 目标列 | 构造方式 |
|--------|---------|
| `race_id` | `m_ID` 直接取值 |
| `tag_id` | `m_isRaceTagId` 直接取值 |
| `name` | 三表联合：取 `race_id`（来自 record 的 `m_ID`）→ 查 TAG_RACE 枚举得 `enum_name` → 查 `s_raceNames` 得 `GLOBAL_KEY`。GLOBAL_KEY 的降级链：优先 `game_strings` 结果，查不到则按规律构造 `GLOBAL_RACE_<ENUM_NAME>`。拿到 GLOBAL_KEY 后，对 14 locale 分别查对应 GLOBAL.txt → 组合成 `ROW(...)::locale_text`。单个 locale 查不到翻译时用 GLOBAL_KEY 原文兜底 |

`locale_text` SQL 构造方式与 keyword_text 一致。

### 6. 写入

```sql
BEGIN;
TRUNCATE card_race;
INSERT INTO card_race (race_id, tag_id, name)
VALUES (...), (...), ...;
COMMIT;
```

### 7. 版本元数据

从 `version` 表取最新 `version_name` + `core_hash`，写入 `pipeline_meta`：

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('card_race', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET
    version_name = EXCLUDED.version_name,
    core_hash = EXCLUDED.core_hash,
    refreshed_at = now();
```

### 8. 验证

写入后检查行数：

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
| **fatal** | `dbf.read_records("CARD_RACE")` 失败 / 写入后 card_race 表为空 |
| **error** | `enum_extractor.extract("TAG_RACE")` 失败（降级：enum_name 为空，GLOBAL_KEY 走规律构造） / `game_strings.load_map("s_raceNames")` 失败（降级：全部走规律构造） / 单个 locale GLOBAL.txt 加载失败（该 locale 降级为 GLOBAL_KEY 原文） |
| **warn** | 单条 race 的 GLOBAL_KEY 在某个 locale 的 GLOBAL.txt 中查不到（该 locale 降级为 GLOBAL_KEY 原文） |

## 管线位置

`card_race` step 依赖 PG `version` 表（写 `pipeline_meta` 时需要 `version_name` + `core_hash`），在 `pipeline/main.py` 的 `STEPS` 中列为 `["version"]`。

tag_registry 中关于 CARD_RACE 的 Step 5 在 card_race step 上线后移除——`race_id` 字段不再写入 `tag_registry.toml`。
