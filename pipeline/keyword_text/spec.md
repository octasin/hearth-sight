# keyword_text — 关键字定义导入

从 `KEYWORD_TEXT` dbf asset 提取关键字定义，全 14 locale 翻译后写入 PG `keyword_text` 表。每次管道运行时 TRUNCATE + 全量重写。

> **前置依赖**：`infra/dbf/`、`infra/strings/`、PG `version` 表（仅写 `pipeline_meta` 用）

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| KEYWORD_TEXT asset | `infra/dbf/` | `dbf.read_records("KEYWORD_TEXT")`，字段结构见 `knowledge/game/dbf-exports/KEYWORD_TEXT.json` |
| `Strings/<locale>/GLOBAL.txt` × 14 | `infra/strings/` 的 `strings.load(locale, "GLOBAL")` | 14 locale 逐个加载，翻译 `m_name` / `m_text` / `m_refText` 三个 GLOBAL_KEY 引用 |
| PG `version` 表 | `SELECT version_name, core_hash FROM version ORDER BY id DESC LIMIT 1` | 写 `pipeline_meta` 用 |

## 输出

PG `keyword_text` 表 — 表结构见 `specs/schema/pg/keyword_text.md`。

每轮运行策略：先查 `pipeline_meta` 判重——若 `version_name` + `core_hash` 匹配则跳过；否则 `TRUNCATE` + `INSERT` 全量覆盖，写入后更新 `pipeline_meta`。

---

## 处理流程

### 1. 版本检测

从 `version` 表取最新 `version_name` + `core_hash`，查 `pipeline_meta WHERE table_name = 'keyword_text'`：

- 无记录 → 首次运行，继续
- `version_name` + `core_hash` 匹配 → 已是最新，跳过
- 不匹配 → 数据过期，继续

### 2. 读取 KEYWORD_TEXT

调用 `dbf.read_records("KEYWORD_TEXT")`。`dbf.is_error(records)` → fatal。

### 3. 加载 14 locale GLOBAL.txt

对 14 个 locale 逐个调用 `strings.load(locale, "GLOBAL")`。单个 locale 失败 → error，该 locale 降级为 GLOBAL_KEY 原文兜底（查不到翻译时直接显示 key 名，比空字符串有信息量），其余 locale 继续。

14 个 locale 按游戏标准顺序：`enUS`, `deDE`, `esES`, `esMX`, `frFR`, `itIT`, `jaJP`, `koKR`, `plPL`, `ptBR`, `ruRU`, `thTH`, `zhCN`, `zhTW`。

### 4. 构建 locale_text

对每条 KEYWORD_TEXT record，构建三个 `locale_text` 列：

| 目标列 | 来源字段 | 构造方式 |
|--------|---------|---------|
| `tag_id` | `m_tagId` | 直接取值 |
| `name` | `m_name` | 对 14 locale 分别查 `global_txts[locale].get(m_name, m_name)`（查不到用 GLOBAL_KEY 原文兜底），组合成 `ROW(...)::locale_text` |
| `text` | `m_text` | 对 14 locale 分别查 `global_txts[locale].get(m_text, m_text)`，组合成 `ROW(...)::locale_text` |
| `ref_text` | `m_refText` | 对 14 locale 分别查 `global_txts[locale].get(m_refText, m_refText)`，组合成 `ROW(...)::locale_text` |
| `note` | `m_noteDesc` | 原文照搬 |
| `sort_order` | `m_tooltipInitOrder` | 直接取值 |

`locale_text` 的 SQL 构造方式与 `card_raw` 一致——使用 `build_locale_text` 工具函数（`src/infra/locale_text.py`），输出 `ROW('enUS_val','deDE_val',...)::locale_text` 形式嵌入 INSERT 语句。

降级策略：单个 locale 查不到翻译 → 用 GLOBAL_KEY 原文兜底（如 `"GLOBAL_KEYWORD_TAUNT"`）。展示端拿到原文至少能看出是哪个 key，比空字符串有信息量。

### 5. 写入

```sql
BEGIN;
TRUNCATE keyword_text;
INSERT INTO keyword_text (tag_id, name, text, ref_text, note, sort_order)
VALUES (...), (...), ...;
COMMIT;
```

locale_text 三列直接在 SQL 中拼接为 `ROW(...)::locale_text` 表达式，标量字段用 `_pg_escape()` 转义后 `,` 拼接 VALUES 列表，单条 `INSERT ... VALUES` 语句一次性写入。数据源为游戏文件，无外部输入，字符串拼接无注入风险。

### 6. 版本元数据

从 `version` 表取最新 `version_name` + `core_hash`，写入 `pipeline_meta`：

```sql
INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at)
VALUES ('keyword_text', %s, %s, now())
ON CONFLICT (table_name) DO UPDATE SET
    version_name = EXCLUDED.version_name,
    core_hash = EXCLUDED.core_hash,
    refreshed_at = now();
```

### 7. 验证

写入后检查行数：

```sql
SELECT COUNT(*) FROM keyword_text;
```

- `count > 0` → 正常完成
- `count = 0` → fatal（KEYWORD_TEXT 不可能为空，说明数据有问题）

---

## 日志与错误处理

日志写入 `logs/pipeline/keyword_text.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | `dbf.read_records("KEYWORD_TEXT")` 失败 / 写入后 keyword_text 表为空 |
| **error** | 单个 locale 的 `strings.load()` 失败（该 locale 所有翻译值置空，其余继续） |
| **warn** | 单条 `m_name` / `m_text` / `m_refText` 在某个 locale 的 GLOBAL.txt 中查不到（该 locale 降级为 GLOBAL_KEY 原文，其余 locale 正常） |

## 管线位置

`keyword_text` step 依赖 PG `version` 表（写 `pipeline_meta` 时需要 `version_name` + `core_hash`），在 `pipeline/main.py` 的 `STEPS` 中列为 `["version"]`。

tag_registry 中关于 KEYWORD_TEXT 的 Step 6 在 keyword_text step 上线后移除——`keyword_name` / `keyword_text` 字段不再写入 `tag_registry.toml`。
