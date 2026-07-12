# set_registry — 系列定义提取管道

从游戏数据源提取系列元数据、解析中文名，写入 `set_registry.toml`。`is_wild` / `is_standard` 由人做最终决策，管道对新系列推导默认值。

> **前置依赖**：`pipeline/version/`、`pipeline/full_cs/`、`infra/strings/`、`infra/enum_extractor/`、`infra/game_strings/`

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| PG `version` | `version` 表 | 版本检测 |
| `dbf.unity3d` | `infra/dbf/` | CARD_SET asset + EventMap asset（`read_records` / `read_event_map`） |
| DLL 枚举 | `infra/enum_extractor/` | `enum_extractor.extract("TAG_CARD_SET")` |
| `GameStrings.cs` | `infra/game_strings/` | `game_strings.load_map("s_cardSetNames")`，返回 `{enum_name: GLOBAL_KEY}` |
| `Strings/zhCN/GLOBAL.txt` | `infra/strings/` 的 `strings.load("zhCN", "GLOBAL")` | 游戏文本 TSV |
| `Strings/zhCN/GLUE.txt` | `infra/strings/` 的 `strings.load("zhCN", "GLUE")` | 年份名 |
| 已有 `set_registry.toml` | `config/set_registry.toml` | 上轮管道产出，人工字段续用 |

## 输出

`config/set_registry.toml` — 数据格式见 `specs/schema/config/set_registry.md`。

## 管道常量

`rotate_year = 2026`。游戏年份推进时需更新此常量。

---

## 处理流程

### 1. 版本检测

从 PG `version` 表取最新 `version_name` 和 `core_hash`。无记录 → fatal。

若 `config/set_registry.toml` 存在且 `metadata.version == version_name` 且 `metadata.core_hash == core_hash` → 跳过退出。

### 2. 加载已有记录

解析 `config/set_registry.toml`（不存在 → 空）。提取已有 `is_wild` 值（`{set_id: is_wild}`）、有非空 `name` 的条目（`{set_id: name}`）、以及 `aliases` / `description`，供 Step 10 保护人工编辑。

### 3. 提取 CARD_SET

调用 `dbf.read_records("CARD_SET")`。`dbf.is_error(records)` → fatal。

从 Records 中取每条记录的字段（字段结构见 `knowledge/game/dbf-exports/CARD_SET.json`）：`m_ID`、`m_releaseOrder`、`m_isCollectible`、`m_isExpansionCardSet`、`m_craftableWhenWild`、`m_setFilterEvent`、`m_standardEvent`。

### 4. 提取 EventMap

调用 `dbf.read_event_map()`。`dbf.is_error(event_map)` → error，所有 `standard_event` 为空，`is_standard` 全部推导为 false。

### 5. 提取 TAG_CARD_SET 枚举

调用 `enum_extractor.extract("TAG_CARD_SET")`（`infra/enum_extractor/`），返回 `{set_id: "ENUM_NAME"}` 字典。`is_error` → fatal。

### 6. 解析 s_cardSetNames

调用 `game_strings.load_map("s_cardSetNames")`（`infra/game_strings/`），返回 `{enum_name: GLOBAL_KEY}` 字典。`is_error` → error，字典为空。

### 7. 加载 GLOBAL.txt

调用 `strings.load("zhCN", "GLOBAL")`（`infra/strings`）。`is_error(global_txt)` → error，字典为空。

### 8. 解析中文名

对每条 CARD_SET 记录，执行三级查找链：

```
m_ID → TAG_CARD_SET 枚举值 → enum_name
     → s_cardSetNames[enum_name] → GLOBAL key
     → GLOBAL.txt[GLOBAL key] → 中文名
```

任一级缺失 → name 为空，后续由 Step 10 的已有 name 保护机制兜底。

### 9. 加载年份名

调用 `strings.load("zhCN", "GLUE")`（`infra/strings`）。`is_error(glue_txt)` → error，年份名为空字符串。

### 10. 构建 set 条目

对每条 CARD_SET 记录按 `m_ID` 升序构建：

**自动字段**（直接映射，每次全量覆盖）：

- `enum_name` — TAG_CARD_SET 枚举值。查不到则字段缺失
- `release_order` — `m_releaseOrder`
- `is_collectible` — `m_isCollectible == 1`
- `is_expansion` — `m_isExpansionCardSet == 1`
- `craftable_when_wild` — `m_craftableWhenWild == 1`
- `set_filter_event` — `m_setFilterEvent` → EventMap 解析的 key 字符串，查不到则为 `""`
- `standard_event` — `m_standardEvent` → EventMap 解析的 key 字符串，查不到则为 `""`

**人工字段**（保护已有值）：

- `name` — Step 8 解析值。解析出非空 → 覆盖。解析为空 → 回退到 Step 2 加载的已有非空 name。两者都空 → `""`
- `aliases` — 若 Step 2 已有非空值 → 保留。否则不写（key 缺失）
- `description` — 若 Step 2 已有非空值 → 保留。否则不写（key 缺失）
- `is_wild` — 若 set 在 Step 2 已有记录中 → 保留原值。新系列 → 按 `specs/schema/config/set_registry.md` 定义的规则推导默认值
- `is_standard` — `standard_event` 匹配已知 pattern（`always` / `never` / `pre_set_rotation_N` / `post_set_rotation_N`）→ 写入推导值。其他/空 → 不写入（字段缺失）

### 11. 写入 TOML

按 `[metadata]` → `[set.<id>]` 顺序输出，set 按 ID 升序。字段按 `specs/schema/config/set_registry.md` 定义的顺序。原子写入：先写 `.tmp`，`os.replace()` 替换。

---

## 日志与错误处理

日志写入 `logs/pipeline/set_registry.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD_SET asset 缺失 / `enum_extractor.extract("TAG_CARD_SET")` 失败 / PG 连接失败 |
| **error** | EventMap asset 缺失 / `game_strings.load_map("s_cardSetNames")` 失败 / GLOBAL.txt 缺失 / GLUE.txt 缺失 |
