---
type: question
created: 2026-08-22
---
# 种族池复合字段设计重审（排序语义 + 绑定/禁用合并）

## 问题

用户裁决（2026-08-22）：composite.label 排序"这个设计看起来不太对劲"。
两个开放点：

1. **排序语义二选一**：`酒馆·种族绑定`（composite.label）排序现状是
   种族名文本字典序（unicode 序）——块内聚类是目的、块间顺序是副作用。
   (a) 干脆做成 special（像 special.race 走 card_race.sort_order，游戏
   序语义正规化）；(b) 保持复合字段，但排序键改为某种显式字符串顺序
   （如 label 前缀序号，使文本序=意图序）。
2. **绑定/禁用合并探索**：`酒馆·种族绑定`（12 个 boolean tag，在场=属于）
   与 `酒馆·禁用种族`（4 个 enum tag 2703/3131-3133，值=被禁池）编码
   相反、语义对偶——能否合并为单一字段族（如"种族池关系"同时呈现
   绑定+禁用）。

## 卡点

排序两案后果未论证（special 化是否给复合字段体系开 special 后门/
字符串顺序是否要 composites.toml 加序号字段）；合并的语义边界未调查
（禁用 4 tag 的值域与多值行为、表格两列的实际展示需求）。

## 解锁条件

调查完成：禁用种族 4 tag 值域实测、两个复合字段在表格列的实际消费
方式；两案影响面对比（special_fields/composites 两体系、sql_builder
排序分支、既有视图 order_by 引用、Python table_views 侧同构实现）。

## 关联

config/composites.toml 两个字段定义；
src/server/search/sql_builder/__init__.py 的 composite.label 分支
（CONCAT_WS 文本键）与 special.race 分支（sort_order→race_id 语义对照）；
出处置由：P4-⑥ 收割讨论（docs/_import/distill-queue.md P4-⑥ 行），
sort 语义一手否决案（"硬编码 special"被否）见当轮记录。
