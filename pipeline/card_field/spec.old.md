# card_field — 管线 Step

`card_field` 是所有字段求值结果的 PG VIEW / MATERIALIZED VIEW。搜索和 API 直接查 card_field。

VIEW 定义由 `web/editor/card_schema/codegen/` 生成（见 `specs/web/editor/card_schema/codegen/spec.md`），管线不参与 SQL 生成。

## 输入

| 来源 | 说明 |
|------|------|
| `card_raw` 表 | 卡牌基础数据 |
| `card_tag` 表 | 卡牌 tag |
| `card_field` VIEW / MATERIALIZED VIEW | 预先创建好的视图（DDL 由编辑器 codegen 产出，人手执行） |

## 管线 Step

card_field 在管线中位于所有基表写入完成后、card_image 之前执行。职责单一：刷新物化视图数据。

### run()

```
run() -> None
  1. 连接 PG
  2. REFRESH MATERIALIZED VIEW card_field
  3. 记录日志
```

不加 `CONCURRENTLY`——炉石卡池规模下普通 REFRESH 足够快，无需额外建唯一索引。

## 搜索层

搜索退化为"字段名 → 列名 + 运算符 → WHERE"。直接从 card_schema.toml 加载字段名 + aliases + type 构建搜索索引，查询时 `FROM card_field WHERE "攻击力" >= 7`。
