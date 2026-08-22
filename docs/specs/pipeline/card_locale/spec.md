# card_locale — 多语言文本存储（已废弃）

> **此管道已废弃。** 多语言文本不再写入独立的 `card_locale` 表，而是作为 `locale_text` 复合列直接写入主表（现 `card_asset_data`）。参见 `specs/pipeline/card_asset_data/spec.md`。

原处理逻辑保留作为历史记录：

## 原输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| CARD asset | `infra/dbf/` | `read_records("CARD")` |
| `version_id` | PG `version` 表 | 取最新 `id` |

## 原输出 — card_locale 表（废弃）

同一条 CARD 记录产出最多 14 行（每种语言一行）。某 locale 某字段无文本时该字段为 `""`。

## 迁移说明

card_raw 管道现在直接在 `card_raw` 行上构建 4 个 `locale_text` 复合列（name、short_name、flavor_text、how_to_get），每条 CARD 一行，无需 14 行的展开。
