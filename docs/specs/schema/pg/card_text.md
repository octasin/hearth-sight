# card_text — PG 表定义

> 精确 DDL 镜像：`sql/schema/card_text.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`card_text` 表存储卡牌文本的渲染结果。由 `pipeline/card_text/` 写入，每卡一行（所有 locale 内联为 `locale_text` 复合列）。

## DDL

```sql
CREATE TABLE card_text (
    version_id         INTEGER NOT NULL,
    dbf_id             INTEGER NOT NULL,
    text_builder_type  INTEGER NOT NULL,
    raw_text           locale_text NOT NULL,
    html_text          locale_text NOT NULL,
    plain_text         locale_text NOT NULL,
    export_text        locale_text NOT NULL,
    PRIMARY KEY (version_id, dbf_id),
    FOREIGN KEY (version_id) REFERENCES version(id) ON DELETE CASCADE,
    FOREIGN KEY (version_id, dbf_id) REFERENCES card_asset_data(version_id, m_id) ON DELETE CASCADE
) PARTITION BY LIST (version_id);

CREATE INDEX idx_card_text_plain_zhcn_trgm ON card_text USING gin (((plain_text)."zhCN") gin_trgm_ops);
CREATE INDEX idx_card_text_plain_enus_trgm ON card_text USING gin (((plain_text)."enUS") gin_trgm_ops);
```

分区由管线在写入前动态创建：

```sql
CREATE TABLE IF NOT EXISTS card_text_v{version_id}
    PARTITION OF card_text FOR VALUES IN ({version_id});
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `version_id` | `INTEGER` | NOT NULL, PK | PG `version` 表 | 版本锚点 |
| `dbf_id` | `INTEGER` | NOT NULL, PK | CARD.`m_ID` | 卡牌 DbfId |
| `text_builder_type` | `INTEGER` | NOT NULL | 反编译代码 | card_text_renderer 的子类标识，区分随从/法术/武器等文本格式 |
| `raw_text` | `locale_text` | NOT NULL | CARD.`m_textInHand` | 原始模板文本，含 `$1`/`$2` 占位符和 `<b>` 标签，14 locale |
| `html_text` | `locale_text` | NOT NULL | 渲染产物 | 含 HTML 标签的格式化文本，14 locale |
| `plain_text` | `locale_text` | NOT NULL | 渲染产物 | 纯文本，搜索匹配目标，14 locale |
| `export_text` | `locale_text` | NOT NULL | 渲染产物 | 含 HTML 标签的格式化文本，brace escaped（`{NAME}` → `{{NAME}}`），换行保留。供 AlphaTool 卡图渲染使用，14 locale |

## 索引

| 索引 | 用途 |
|------|------|
| `idx_card_text_plain_zhcn_trgm` | web 中文描述全文搜索 ILIKE |
| `idx_card_text_plain_enus_trgm` | web 英文描述全文搜索 ILIKE |
| `idx_card_text_dbf_id` | `dbf_id` — 跨版本历史查询（单卡文本变更时间线） |

## 消费者

| 模块 | 用途 |
|------|------|
| `card_snapshot` 管道 | 构建 JSONB 快照的 text 段 |
| web 搜索 | 全文搜索（`plain_text` ILIKE）、字段限定查询（`描述:战吼`） |
| 详情面板 | 卡牌描述文本展示 |
