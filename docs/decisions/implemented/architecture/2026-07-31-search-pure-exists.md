# Decision: 搜索数据源回归纯 EXISTS（物化与全字段 VIEW 均否决）

Status: implemented

## Problem

搜索想要"一表查询"：一次查询拿到所有可搜字段，而不是基表 + 一堆子查询。
候选路三条：物化视图 / 全字段普通 VIEW / 回归纯 EXISTS。

## Decision

搜索不依赖任何 card_field VIEW/物化，走基表 + 纯 EXISTS 实时查询：
base table `card_asset_data`，tag 条件由 SQL builder 生成 EXISTS 子查询
（`src/server/search/sql_builder/`，不 JOIN card_tag）。tag 标注演进只改
registry 配置 + SQL 生成逻辑，无 VIEW/物化/刷新维护。展示层（详情面板）
同为实时查询。

## Alternatives considered

演进是**多阶段**否决，非一次性三选一。前史（2026-08-22 回填修正，
当日记忆 + git 锚 e64e36f 实证）：**7-12 管线物化胜出**（Python 求值器
+ INSERT card_field）→ **7-13 即推翻为 VIEW 直译**——中间件
（FieldDef/SourceEntry 对象层）系过度抽象；VIEW 消灭"如何验证完备性"
问题（只有一份 SQL 生成模板，VIEW 查出即正确）；宽表裁决仍生效。
7-15 codegen 落地（generate_view_sql 纯函数）。原时间线"物化初案
7-26 否决"日期不准——总档追记失真，物化实际死于 7-13。7-26 前后的
PG 物化视图评估否决（不支持声明式分区）系 VIEW 期内的插曲：

**物化视图（7-26 评估否决）。** PG 物化不支持声明式分区，与本库
分区化方向直接冲突，且数据量大不好做分区（用户 2026-08-22 补充确认：
维护难度当时没啃下来）；composite/special 字段定义演进要 DROP+CREATE+全量
重算；只物化贵字段 ≠ 一表查询，普通 tag 仍绕不开 EXISTS。

**全字段普通 VIEW（7-26 物化死后的降级方案，经一轮验证完备性架构辩论
"VIEW 直译"胜出而上位，2026-07-31 终究否决）。** 每列 correlated subquery，
WHERE 引用列对每行点查不可消除，比 EXISTS 慢一个量级；PG 有投影裁剪 +
filter 短路，唯一真实陷阱是 `SELECT *` 强制全列求值——不够；composite/
special 字段增改仍需重建 VIEW 定义。

## Consequences

放弃一表查询：SQL builder 按 source 分派维持混合逻辑（tag/asset/special
各自 handler）。物化路线正式关闭，后无复辟（2026-08-22 复核：PG 物化视图
0 张、sql/functions 无 card_field、spec 与实现一致均为 EXISTS）。

来源: _import/claude-memory/project_card_field_search_pure_exists.md
（2026-08-22 回填；用户确认 2026-07-31 拍板记述属实，"展示层是否也实时查"
的待确认尾巴同日闭环：是）
