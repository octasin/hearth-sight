---
type: question
created: 2026-08-22
---
# locale_text 双引号访问陷阱要不要消除

## 问题

locale_text 复合字段访问 `(col)."zhCN"` 的字段名必须双引号——不加引号被
SQL 折叠成小写报 `未找到字段 "zhcn"`、加单引号则成字符串字面量。人写
SQL 极易翻车（判例：pg-pitfalls 记载的小写折叠 + 2026-08-22 连环两翻
——单引号误用当日实发）。要不要从结构上消除这个陷阱？

## 卡点

消除方案各有后果，未论证：候选如 ①类型字段名小写化（zhcn）——丢
locale 代号惯例（enUS/zhCN 混合大小写是外部世界的写法）；②包装函数
`locale_get(col, 'zhCN')`——每访问点多一层函数调用，索引/计划影响未
评；③其他（视图展开/操作符）。影响面未清点：全部消费 SQL（sql_builder
点路径、PG 函数、tag_label 等）、specs、pg-pitfalls 记载均需随动。

## 解锁条件

影响面清点完成（grep 全仓复合字段访问点计数 + 分类）+ 各候选方案的原型
评估（至少 ①小写化与②包装函数的可运行对比：写法、查询计划、波及文件
数），摆出方案对比表供裁决；论证须含"不消除、只加防线的下限方案"。

## 关联

docs/notes/pg-pitfalls.md「SQL 手查按语言筛选」节（陷阱记载+翻车判例）；
sql/types/locale_text.sql（类型定义，字段名带引号的源头）；
decisions/implemented/architecture/2026-07-12-locale-text-composite.md
（复合类型决策，Consequences 引号纪律条）。
