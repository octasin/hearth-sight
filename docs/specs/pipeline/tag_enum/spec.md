# tag_enum — 枚举标签表填充

从 `GameStrings.cs` 自动发现所有 `s_*Names` Map 变量，走 `enum_extractor` → `game_strings` → `GLOBAL.txt` 翻译链填充 PG `tag_enum` 表。每次管道运行时 TRUNCATE + 全量重写。

> **前置依赖**：`infra/enum_extractor/`、`infra/game_strings/`、`infra/strings/`、`infra/locale_text/`、PG `version` 表、`pipeline/full_cs/`

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| GameStrings.cs 发现 | `infra/game_strings/` 的 `discover_maps()` | 扫描所有 `s_*Names` Map 变量，产出 `{variant_name: enum_class}` 字典 |
| DLL 枚举 | `infra/enum_extractor/` | `enum_extractor.extract(enum_type)` 对每个 `enum_class` 调用，产出 `{value: enum_name}` |
| `s_*Names` 映射 | `infra/game_strings/` 的 `load_map(variant_name)` | 每个 variant 产出 `{enum_name: GLOBAL_KEY}` |
| `Strings/<locale>/GLOBAL.txt` x 14 | `infra/strings/` 的 `strings.load(locale, "GLOBAL")` | 14 locale 逐个加载，翻译 GLOBAL_KEY → 本地化文本 |

## 输出

PG `tag_enum` 表 — 表结构见 `specs/schema/pg/tag_enum.md`。策略：`TRUNCATE` + `INSERT` 全量覆盖，`pipeline_meta` 追踪版本。

---

## 处理流程

### 1. PG 连接 + DDL

连接 PG。失败 → fatal。执行 DDL（`locale_text` type + `tag_enum` 表 + `pipeline_meta` 表）。

### 2. 版本检测

从 PG `version` 表取最新 `version_name` 和 `core_hash`。无记录 → fatal。

查 `pipeline_meta` 表中 `table_name = 'tag_enum'` 的记录。若 `version_name` 和 `core_hash` 均匹配 → 跳过退出。

### 3. 发现 s_*Names maps

调用 `game_strings.discover_maps()` 获取所有 `{variant: enum_class}` 映射。

失败 → fatal。

### 4. 提取枚举

对 Step 3 发现的每个唯一 `enum_class`，调用 `enum_extractor.extract(enum_class)`。单个失败 → error，跳过该 `enum_class`。

全部失败 → fatal。

产出 `{enum_class: {value: enum_name}}`。

### 5. 加载 game string maps

对每个 variant，调用 `game_strings.load_map(variant)`。单个失败 → error，跳过该 variant。

产出 `{variant: {enum_name: GLOBAL_KEY}}`。

### 6. 加载 14 locale GLOBAL.txt

对 14 locale 逐个调用 `strings.load(locale, "GLOBAL")`。单个失败 → error，该 locale 所有翻译值降级为 `enum_name`。

产出 `{locale: {GLOBAL_KEY: translated_text}}`。

### 7. 组装并写入

对每个 `(enum_class, variant)` 组合，遍历 Step 4 的枚举值：

```
for each (value, enum_name) in enum_class:
    GLOBAL_KEY = gs_maps[variant][enum_name]  # 可能为 None
    for each locale:
        if GLOBAL_KEY exists and translation is non-empty → translation
        else → enum_name  (fallback, NEVER GLOBAL_KEY)
    build_locale_text() → SQL ROW expression
```

写入：

```sql
BEGIN;
TRUNCATE tag_enum;
INSERT INTO tag_enum (enum_class, variant, value, label) VALUES ...;
COMMIT;
```

写入后 `SELECT COUNT(*)` 验证。0 行 → fatal。

### 8. pipeline_meta

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('tag_enum', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET ...;
```

---

## 数据流

```
GameStrings.cs
     │
     ├── discover_maps() → {variant: enum_class}
     │                          │
     │         ┌────────────────┤
     │         ▼                ▼
     │   enum_class 集合    variant 列表
     │         │                │
     │         ▼                ▼
     │   enum_extractor    load_map()
     │   {value: enum}     {enum: GLOBAL_KEY}
     │         │                │
     │         └────┬───────────┘
     │              ▼
     │         Join + strings.load(locale, "GLOBAL") × 14
     │              │
     │              ▼
     │         build_locale_text()
     │              │
     │              ▼
     └──→  TRUNCATE + INSERT tag_enum
                       │
                       ▼
                  pipeline_meta
```

## 降级链

| 条件 | 结果 |
|------|------|
| `GLOBAL_KEY` 存在 + GLOBAL.txt 有非空翻译 | 使用翻译文本 |
| `GLOBAL_KEY` 存在 + GLOBAL.txt 无此 key 或值为空 | **`enum_name`** |
| `GLOBAL_KEY` 不存在（gs_map 未覆盖该 enum_name） | **`enum_name`** |

关键约束：**fallback 永远直接到 `enum_name`，不使用 `GLOBAL_KEY` 作为显示文本**。

## 日志与错误处理

日志写入 `logs/pipeline/tag_enum.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / `discover_maps()` 失败 / 所有 `enum_extractor` 调用均失败 / PG 连接失败 / 写入后空表 |
| **error** | 单个 `enum_class` 提取失败 / 单个 `variant` 的 `load_map` 失败 / 单个 locale GLOBAL.txt 失败 |
| **warn** | GLOBAL_KEY 在某个 locale 查不到或翻译值为空 |
