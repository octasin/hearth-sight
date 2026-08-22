# keyword_text — PG 表定义

> 精确 DDL 镜像：`sql/schema/keyword_text.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`keyword_text` 表存储关键字定义（名称 + 规则描述 + 引用文本），与 `dbf.unity3d` 中 `KEYWORD_TEXT` asset 同名。全局唯一，不随版本变化——每次管道重跑时 TRUNCATE + 全量覆盖。由 `pipeline/keyword_text/` 写入。

多语言文本使用 `locale_text` 复合类型内联存储，14 locale 全量保存。

## DDL

```sql
CREATE TABLE keyword_text (
    tag_id     INTEGER PRIMARY KEY,
    name       locale_text NOT NULL,
    text       locale_text NOT NULL,
    ref_text   locale_text NOT NULL,
    note       TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `tag_id` | `INTEGER` | PK | KEYWORD_TEXT.`m_tagId` | 关键字对应的 tag ID |
| `name` | `locale_text` | NOT NULL | KEYWORD_TEXT.`m_name` → 14 locale GLOBAL.txt | 关键字显示名（如 `"zhCN"` = "嘲讽"）。降级链：GLOBAL.txt 对应 locale → 空字符串 |
| `text` | `locale_text` | NOT NULL | KEYWORD_TEXT.`m_text` → 14 locale GLOBAL.txt | 关键字规则描述（如 "敌人必须攻击该随从。"） |
| `ref_text` | `locale_text` | NOT NULL | KEYWORD_TEXT.`m_refText` → 14 locale GLOBAL.txt | 被其他关键字引用时的文本。大多数 locale 下与 `text` 相同，少数不同（如亡语被战吼引用时用简版描述） |
| `note` | `TEXT` | NOT NULL | KEYWORD_TEXT.`m_noteDesc` 原文 | 开发者注释（英文，如 `"Taunt\n"`） |
| `sort_order` | `INTEGER` | NOT NULL | KEYWORD_TEXT.`m_tooltipInitOrder` | 游戏内 tooltip 排序权重，0 ~ 1,820,000。可用于 UI 关键字列表排序 |

## locale_text 取值

`name` / `text` / `ref_text` 的值来源相同：对每个 locale，用 `m_name` / `m_text` / `m_refText` 的 GLOBAL_KEY 去该 locale 的 GLOBAL.txt 中查。查到则取翻译值，查不到则用 GLOBAL_KEY 原文兜底（如 `"GLOBAL_KEYWORD_TAUNT"`）。

## 消费者

| 模块 | 用途 |
|------|------|
| web 搜索 / 详情面板（代码实时求值） | keyword/ref_keyword 列表实时生成（`card_tag` 筛选 `is_power_keyword` / `is_reference`），消费端按需用 `tag_id = ANY($1)` 查询 name/text/ref_text |
| web 搜索 | 启动时加载全表构造 `{name: tag_id}` 反向映射，`关键字:嘲讽` → tag_id → `= ANY(keywords)` |
| web 详情面板 | 实时求值 keyword 列表后，批量查 `name`（徽章显示）、`text`（tooltip 正文）、`ref_text`（被引用时简版） |
| web 搜索 | 关键字筛选（`关键字:嘲讽`） |
| web 详情面板 | 关键字 tooltip 文本渲染。当前语言取 `text ->> 'zhCN'` / `ref_text ->> 'zhCN'`，多语言时切换 locale field |
