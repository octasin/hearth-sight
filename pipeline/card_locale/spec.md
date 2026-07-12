# card_locale — 多语言文本存储

web 高频查询走此窄表，不碰 `card_raw.data` JSONB。由 `card_raw` 管道在同一事务中产出——不独立运行，不在 DAG 中。

> `card_raw/pipeline.py` 解析 CARD 后同时写入 `card_raw` 和 `card_locale` 两张表。解析一次 CARD，同一事务 commit，保证两表永远一致。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| CARD asset | `infra/dbf/` | `read_records("CARD")` |
| `version_id` | PG `version` 表 | 取最新 `id` |

## 输出 — card_locale 表

表结构见 `specs/schema/pg/card_locale.md`。同一条 CARD 记录产出最多 14 行（每种语言一行）。某 locale 某字段无文本时该字段为 `""`。

> `card_raw.data` JSONB 中保留原多语言字段——`card_locale` 是冗余抽取，`card_raw.data` 保持自包含。

---

## 处理流程（在 card_raw 管道内执行）

card_raw 管道解析 CARD 后，对每条记录遍历 14 种 locale，展开多语言字段并写入。流程细节见 `pipeline/card_raw/spec.md`。

### 多语言字段展开

结构为 `{"m_locValues": [...], "m_locId": N}` 的 dict。将 `m_locValues` 数组按固定索引展开为 `{locale: text}`，丢弃 `m_locId`：

| 索引 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|------|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| locale | enUS | deDE | esES | esMX | frFR | itIT | jaJP | koKR | plPL | ptBR | ruRU | thTH | zhCN | zhTW |

数组长度 ≠ 14 → fatal（格式变更，需更新映射表）。

涉及 4 个字段：`m_name`、`m_shortName`、`m_flavorText`、`m_howToGetCard`。逐个读取 `m_locValues[locale_index]`，值为 `None` → `""`。

## 日志与错误处理

由 card_raw 管道统一处理（同一事务，同一 `ErrorTracker`）。

## 边界情况

- **某字段在某 locale 无文本**：值为 `""`（正常，不 log）
- **重复运行**：card_locale 已有数据 → 跳过
- **card_raw 数据晚于 card_locale**：FK 会拒绝 INSERT，先跑 card_raw 再重跑本管道

## 消费者

| 模块 | 用途 |
|------|------|
| `web/cards/` | 卡牌列表/详情展示，按 locale 过滤 |
| `web/search/` | 卡牌名搜索 |
