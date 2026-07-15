# card_text — 文本渲染与导入

从 `card_raw` 读取卡牌原始数据，用 card_text_renderer 渲染描述文本，写入 `card_text` 表。

> **前置依赖**：
> - `pipeline/version/` — version 行必须已存在
> - `pipeline/card_raw/` — card_raw 必须有同版本数据

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `card_raw` | PG | 最新 `version_id` 的全部卡牌数据 |
| card_text_renderer | `src/card_text_renderer/` | 各 builder type 的 Python 实现 |

> card_text_renderer 负责将 `m_textInHand` 模板解析为可读文本（`$1`/`$2` 占位符替换、`<b>` 标签处理、引用链展开）。其实现细节不在本 spec 范围内——此处只定义管道的输入输出契约。

## 输出 — card_text 表

表结构见 `specs/schema/pg/card_text.md`。每卡一行，14 locale 的渲染文本内联为 `locale_text` 复合列。

**设计决策**：
- `text_builder_type` 冗余存储：此值已存于 `card_raw.data.CARD.m_cardTextBuilderType`，但冗余一列可避免 JSONB 深层取值，便于按 type 批量查询
- 空文本用 `''` 而非 NULL：部分卡某些 locale 无文本，统一用空字符串避免 NULL 检查
- `ON DELETE CASCADE`：card_raw 行被删除时自动清理对应 text
- locale 维度从行变为列：14 locale × 4 文本类型（raw/html/plain/export）= 4 个 `locale_text` 复合列，每卡一行

## 14 种 locale

```
enUS, deDE, esES, esMX, frFR, itIT, jaJP, koKR, plPL, ptBR, ruRU, thTH, zhCN, zhTW
```

索引顺序与 `pipeline/card_raw/` 中多语言字段展开一致，对应 `locale_text` composite type 的 field 顺序。

---

## 处理流程

管道入口根据 C# builder 文件是否变更（`cs_changed` 标志，由 `tools/decompile.md` 检测）分为两条路径：

- **cs_changed=False（常规路径）**：Step 3-6，直接 DELETE + INSERT 渲染文本
- **cs_changed=True（codegen 路径）**：先走 `tools/codegen.md` 的自动修改渲染器流程（git 基线 → ccb 修改 → importlib.reload → diff → HTML 报告），再走常规渲染

以下描述常规路径各步骤。

### 1. 获取 version_id

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 2. 验证 card_raw 数据

```sql
SELECT COUNT(*) FROM card_raw WHERE version_id = %s;
```

无数据 → fatal（card_raw 管道未运行）。

### 3. 完整性验证

```sql
SELECT COUNT(*) FROM card_text WHERE version_id = %s;
```

- 有数据 → 已完成，跳过
- 无数据 → 正常导入

### 4. 渲染并写入

整个 DELETE + INSERT 包在一个事务中：

```python
BEGIN;
DELETE FROM card_text WHERE version_id = %s;

for each (version_id, dbf_id) in card_raw WHERE version_id = latest:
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

    plain_texts = {loc: strip_html_tags(html_texts[loc]) for loc in LOCALES}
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

## 日志与错误处理

日志写入 `logs/pipeline/card_text.log`。fatal 级别弹出 toast 通知。重复运行跳过仅写日志，不弹通知。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / card_raw 无同版本数据 / PG 连接失败 |
| **error** | 单卡单 locale 渲染失败（降级用原文） / 卡牌缺少 `CARD` 或 `m_textInHand` |

所有 error 降级后管道继续，结束时累计 error 数 > 0 则 exit code ≠ 0。

## 边界情况

- **某卡某 locale 无文本**：`m_textInHand[locale]` 为空字符串或不存在 → `html_text`/`plain_text`/`export_text` 均为 `''`
- **card_text_renderer 实现不完整**：仅有 `default_0` 时，`text_builder_type` 仍写卡牌实际值，`html_text` 按 `default_0` 渲染。后续补充 builder 后重跑即可修正
- **重复运行**：DELETE + INSERT 在同一事务，幂等覆盖
- **locale 列表变更**：若游戏新增或删除语言，需同步更新管道中的 locale 列表
