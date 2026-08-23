---
type: question
created: 2026-08-22
---
# 种族池复合字段设计重审（排序语义 + 绑定/禁用合并）

## 问题

用户裁决（2026-08-22）：composite.label 排序"这个设计看起来不太对劲"。
三个开放点：

1. **排序语义二选一**：`酒馆·种族绑定`（composite.label）排序现状是
   种族名文本字典序（unicode 序）——块内聚类是目的、块间顺序是副作用。
   (a) 干脆做成 special（像 special.race 走 card_race.sort_order，游戏
   序语义正规化）；(b) 保持复合字段，但排序键改为某种显式字符串顺序
   （如 label 前缀序号，使文本序=意图序）。
2. **绑定/禁用合并探索**：`酒馆·种族绑定`（12 个 boolean tag，在场=属于）
   与 `酒馆·禁用种族`（4 个 enum tag 2703/3131-3133，值=被禁池）编码
   相反、语义对偶——能否合并为单一字段族（如"种族池关系"同时呈现
   绑定+禁用）。
3. **compute.py 存废**（2026-08-24 并入，用户裁决本轮不判定）：复合字段的
   每卡计算引擎 `src/infra/compute.py`（CompositeEngine，181 行 + 549 行
   legacy 测试，战役换入暂停）全仓零消费者——同构逻辑被两条活路取代
   （SQL 侧 composite_registry + table_views 各视图直查）。**与第 2 点联动**：
   若合并方案需要一个统一的每卡计算引擎，compute.py 是现成骨架（保留理由）；
   否则按 search.py 死代码判例删除（git 考古可复原）。test_compute 在裁决前
   维持原样未动。

## 卡点

排序两案后果未论证（special 化是否给复合字段体系开 special 后门/
字符串顺序是否要 composites.toml 加序号字段）；合并的语义边界未调查
（禁用 4 tag 的值域与多值行为、表格两列的实际展示需求）；compute.py
存废绑定于合并方案选型（是否需要 Python 侧每卡引擎）。

## 解锁条件

调查完成：禁用种族 4 tag 值域实测、两个复合字段在表格列的实际消费
方式；两案影响面对比（special_fields/composites 两体系、sql_builder
排序分支、既有视图 order_by 引用、Python table_views 侧同构实现）；
合并方案定型后连带裁决 compute.py 存废。

## 关联

config/composites.toml 两个字段定义；
src/server/search/sql_builder/__init__.py 的 composite.label 分支
（CONCAT_WS 文本键）与 special.race 分支（sort_order→race_id 语义对照）；
src/infra/compute.py:14-181 + tests/infra/test_compute.py（死代码候选，
战役报告 decision 2026-08-24-tests-rewrite-report 病理 8"测死代码"条目）；
出处置由：P4-⑥ 收割讨论（docs/_import/distill-queue.md P4-⑥ 行），
sort 语义一手否决案（"硬编码 special"被否）见当轮记录。
