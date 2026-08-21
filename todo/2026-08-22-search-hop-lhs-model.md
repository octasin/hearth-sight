---
type: task
created: 2026-08-22
---
# 搜索 hop 语法按本意模型收口（card_id->属性 复合左值）

## 目标

把 hop 解析从"嵌套单元递归"改回本意模型 `「card_id->某属性」:「具体内容」`：
跳转链与属性共同构成左值，冒号右侧只能是该属性类型的值表达——箭头右侧
不再接受任意完整单元（现状漂移见 specs/web/search/condition.md resolve 节
记法债务②，箭头对称妥协①顺带一并考虑）。

## 判据

- parser 的 hop 分支改为复合左值结构，箭头右接 fulltext/嵌套单元等非法
  形态显式拒绝（测试覆盖正跳/反跳/链式/非法形态）；
- spec「跳转（待定）」节按本意模型转正，glossary 左值/右值词条 hop 子句
  随之简化；
- 存量用法核对：card_views.toml / 已存搜索中 `->`、`<-` 用法迁移无遗漏。

## 关联

specs/web/search/condition.md resolve 节（记法债务与本意模型原文，用户
2026-08-22 口述）；src/server/search/parser.py `_parse_unit` hop 分支；
出处置由：用户裁决立卡（有界修正、目标态成文，与 MultiAltText 卡同型，
区别于无期限功能构想）。
