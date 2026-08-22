# Decision: locale_text 复合类型——多语言列内联取代独立翻译表

Status: implemented

## Problem

多语言文本原以独立表 card_locale 承载：`(version_id, dbf_id, locale,
name, short_name, flavor_text, how_to_get)`——**每卡 14 行**（一 locale
一行），消费端取值要 JOIN + `WHERE locale = 'zhCN'`，语言维度独立于
字段维度撑开表结构。

## Decision

**locale_text 复合类型内联**（2026-07-12~13 定案）：14 个 TEXT 字段按
固定 locale 顺序组成 composite type（定义 `sql/types/locale_text.sql`），
多语言字段以单列内联进主表：

- card_asset_data（时为 card_raw）吸收 card_locale 四列：name /
  short_name / flavor_text / how_to_get 各成一个 locale_text 列——
  14 行/卡塌缩为 4 列/卡；
- card_text 四个文本列（raw/html/plain/export）locale_text 化；
- card_locale 表与管线移除（spec 存档带已废弃横幅）；
- 查询侧语言筛选走点路径 `(cr.name)."zhCN"`（搜索 SQL 适配
  cl_zh/ct_zh 列名 → 点路径；2026-08-23 起查询侧唯一写法改为
  `->>` 操作符，见 2026-08-23-locale-text-arrow-operator）。

## Alternatives considered

<!-- alternatives-not-recorded -->
（2026-07-12 讨论的备选方案未存档；迁移实录仅记最终形态。）

## Consequences

复合类型的下游代价清单（皆有仓内判例）：

- **psycopg2 `SELECT *` 必须 `register_composite`**——否则得到裸字符串，
  下游 `.get()` 即炸（pg-pitfalls「locale_text 读取」节）；
- **CSV COPY 通道死**：`COPY FROM` 解析复合类型的 CSV 表示直接 crash
  PG（2026-07-25 全量重建实测，pg-pitfalls「COPY FROM CSV 不支持
  composite type」节）——dump/restore 走 `pg_dump --format=custom` 或
  从原始源重导；
- **JSONB 序列化连锁**：复合列进 JSONB 时变字符串，恢复代码须兼容；
- **查询引号纪律**：点路径 `(col)."zhCN"` 字段名必须双引号（折叠小写即报错）
  ——2026-08-23 起由 `col ->> 'zhCN'` 操作符消除（决策见
  2026-08-23-locale-text-arrow-operator；点路径仅存于 locale_get CASE 分支与
  GIN 表达式索引定义）。

换来的是：单表直查、语言筛选点路径、列数不随 locale 膨胀、14 行/卡
的行数膨胀消失。

连带判例：迁移 DROP 旧表时发现 spec DDL 里的 FK 在实库不存在（card_
asset_data 的 FK 因 hsdata 历史版本早被有意删除）——DROP CASCADE 只
跟随实际 FK，与 spec 无关（规则入 pg-pitfalls「FK 不要盲目保留」节
连带段）。同期的 verify_integrity 动态表发现（替代硬编码表清单）随
本次迁移进入 src/infra/pg.py。

来源: _import/claude-memory/project_pg_locale_text_migration.md
（2026-08-22 回填，P3-②；现状核对=在世：locale_text 类型定义、
card_asset_data 九个 locale_text 列、card_text 四列、废弃 spec 横幅）
