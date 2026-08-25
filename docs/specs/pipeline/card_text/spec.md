# card_text — 文本渲染与导入

从 `card_asset_data` 读取卡牌原始数据，用 card_text_renderer 渲染描述文本，写入 `card_text` 表。

> **前置依赖**：
> - `pipeline/version/` — version 行必须已存在
> - `pipeline/card_asset_data/` — card_asset_data 必须有同版本数据
> - `pipeline/card_tag/` — card_tag 必须有同版本数据（渲染时 tag 值替换）
> - `pipeline/card_counterpart/` — 顺序锁（确保 card_counterpart 先写入）
> - `pipeline/card_related/` — 顺序锁（确保 card_related 先写入）

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `card_asset_data` | PG | 最新 `version_id` 的全部卡牌数据（`m_textInHand`、`m_cardTextBuilderType`、`m_noteMiniGuid`） |
| `card_tag` | PG | 最新 `version_id` 的全部 tag 数据（用于渲染时 tag 值替换） |
| card_text_renderer | `src/pipeline/card_text/renderer/` | 各 builder type 的 Python 实现 |

> card_text_renderer 负责将 `m_textInHand` 模板解析为可读文本（`$1`/`$2` 占位符替换、`<b>` 标签处理、引用链展开）。其实现细节不在本 spec 范围内——此处只定义管道的输入输出契约。

## 输出 — card_text 表

表结构见 `specs/schema/pg/card_text.md`。每卡一行，14 locale 的渲染文本内联为 `locale_text` 复合列。

**设计决策**：
- `text_builder_type` 冗余存储：此值已存于 `card_raw.data.CARD.m_cardTextBuilderType`，但冗余一列可避免 JSONB 深层取值，便于按 type 批量查询
- 空文本用 `''` 而非 NULL：部分卡某些 locale 无文本，统一用空字符串避免 NULL 检查
- `ON DELETE CASCADE`：card_asset_data 行被删除时自动清理对应 text
- locale 维度从行变为列：14 locale × 4 文本类型（raw/html/plain/export）= 4 个 `locale_text` 复合列，每卡一行

## 14 种 locale

```
enUS, deDE, esES, esMX, frFR, itIT, jaJP, koKR, plPL, ptBR, ruRU, thTH, zhCN, zhTW
```

索引顺序与 `pipeline/card_raw/` 中多语言字段展开一致，对应 `locale_text` composite type 的 field 顺序。

---

## 处理流程

### 0. 端口新鲜度门禁（先于幂等跳过）

`freshness.py` 刷新 `artifacts/card_text_cs/`（clean → 从 full_cs 拷贝 factory+builders → 写 version），
对比基线 HEAD：

- **无差异** → 端口与 C# 一致，进入常规路径。
- **有差异** → 查 `config/builder_coverage.toml` 的 `[metadata]` 人工确认位：
  - `ported_for_version/core_hash` **匹配当前版本**（人工移植已完成）→ 前滚基线
    （git commit），进入常规路径；
  - **不匹配** → 写欠账清单 `card_text_cs/pending_changes.toml` 并 **fatal fail-closed**。
    管线内不运行任何 agent/代码生成；人工移植协议见 `porting-guide.md`。

> 门禁位于幂等跳过**之前**：已存在的行不能绕过端口欠账检查——"完整"退出 + 过期端口
> 会把错误文本送进 card_image（图面文字烙的是 card_text zhCN export）。

### 常规路径

Step 3-6：幂等检查（已有本版本行则跳过，`--force` 跳过检查）→ DELETE + INSERT 渲染文本。

### 1. 连接 PG 并建表/分区

创建 `locale_text` composite type（如不存在），创建 `card_text` 分区父表及 trigram 索引。DDL 见 `schema/pg/card_text.md`。

在写入前确保当前版本的分区存在：

```sql
CREATE TABLE IF NOT EXISTS card_text_v{version_id}
    PARTITION OF card_text FOR VALUES IN ({version_id});
```

### 2. 获取 version_id

通过 `get_current_version()` 计算 `version_name + core_hash`，在 PG `version` 表中查找对应的 `id`。无匹配 → fatal。

### 3. 验证 card_asset_data 数据

验证 `card_asset_data` 存在必要列（`m_textinhand`、`m_cardtextbuildertype`、`m_noteminiguid`），且同版本有数据行。缺列或缺数据 → fatal。

### 4. 反编译变更检测

从 `full_cs` 提取 builder `.cs` 文件，对比上次快照的 git diff。有变动走覆盖率门禁：`config/builder_coverage.toml` 人工确认位（ported_for_version/core_hash）匹配则前滚基线放行，否则写 `config/pending_changes.toml` 欠账锚点并 fatal fail-closed（docs/decisions/implemented/architecture/2026-08-20-card-text-port-freshness-gate.md）。无变动走常规路径。

### 5. 渲染并写入

整个 DELETE + INSERT 包在一个事务中：

```python
BEGIN;
DELETE FROM card_text WHERE version_id = %s;

for each (version_id, dbf_id) in card_asset_data WHERE version_id = latest:
    text_builder_type = card_data["CARD"].get("m_cardTextBuilderType", 0)

    # 为 14 locales 分别渲染，收集结果
    raw_texts = {loc: card_data["CARD"].get("m_textInHand", {}).get(loc, "") for loc in LOCALES}
    html_texts = {}
    for loc in LOCALES:
        try:
            html_texts[loc] = build_text(card_data, loc)
        except Exception:
            html_texts[loc] = raw_texts[loc]  # 降级：用原文
            log error

    html_cols = {loc: _normalize_newlines(strip_layout_markers(html_texts[loc])) for loc in LOCALES}
    plain_texts = {loc: _normalize_newlines(
        strip_html_tags(strip_layout_markers(html_texts[loc])), replacement="") for loc in LOCALES}
    export_texts = {loc: brace_escape(html_texts[loc]) for loc in LOCALES}

    # 构建 4 个 locale_text 复合值，INSERT 一行
    INSERT INTO card_text (version_id, dbf_id, text_builder_type,
                           raw_text, html_text, plain_text, export_text)
    VALUES (%s, %s, %s,
            ROW(...)::locale_text, ROW(...)::locale_text,
            ROW(...)::locale_text, ROW(...)::locale_text)

COMMIT;
```

每卡产出一行，14 locale 的文本分别编入 4 个 `ROW(…)::locale_text` 值。

**四个文本列的处理差异**：

| 列 | 处理 |
|----|------|
| `raw_text` | 原始 `m_textInHand`，不做任何处理 |
| `html_text` | `build_text()` 产物，剥排版标记（`[x][b][d]`/`_`），换行归一化为空格（`\n` → ` `） |
| `plain_text` | `build_text()` 产物剥排版标记 + 去 HTML 标签，换行直接删除（`replacement=""`） |
| `export_text` | `build_text()` 产物做 brace escape（`{NAME}` → `{{NAME}}`），**保留**换行与排版标记（注入引擎后正常消费） |

> `_normalize_newlines` 只应用于 `html_text` 和 `plain_text`（展示/搜索用途）。`export_text` 保留原始换行——AlphaTool 需要 `\n` 来正确处理卡牌描述的换行。

**修复原则**：`raw_text` 是唯一源——三个衍生列同源于 `build_text()` 单趟输出
（`src/pipeline/card_text/main.py`），**衍生列之间禁止互推**。历史数据修复 =
从 raw_text 重跑渲染，不从 html/plain/export 互相重建（html 的 `\n` 已归一为
空格不可逆，export→plain 式捷径只是掩盖这一点的 workaround；判例：2026-08-04
DRG_068 `被 冻结` 多余空格，用户裁决 2026-08-22 定原则；同日删除从 html_text
重建 plain_text 的过时错误数修脚本——修复一律走本原则）。

## 日志与错误处理

日志写入 `logs/pipeline/card_text.log`。fatal 级别弹出 toast 通知。重复运行跳过仅写日志，不弹通知。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / card_asset_data 无同版本数据 / 必要列缺失 / PG 连接失败 |
| **error** | 单卡单 locale 渲染失败（降级用原文） / 卡牌缺 `CARD` 或 `m_textInHand` 非 dict（上游入口归一后 NULL 不复存在——见 card_asset_data spec 步骤 8，此处为防御分支） |

所有 error 降级后管道继续，结束时累计 error 数 > 0 则 exit code ≠ 0。

## 边界情况

- **某卡某 locale 无文本**：`m_textInHand[locale]` 为空字符串或不存在 → `html_text`/`plain_text`/`export_text` 均为 `''`
- **card_text_renderer 实现不完整**：仅有 `default_0` 时，`text_builder_type` 仍写卡牌实际值，`html_text` 按 `default_0` 渲染。后续补充 builder 后重跑即可修正
- **重复运行**：DELETE + INSERT 在同一事务，幂等覆盖
- **locale 列表变更**：若游戏新增或删除语言，需同步更新管道中的 locale 列表
