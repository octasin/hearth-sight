# Decision: sql/functions apply 脚本——事务回滚式 dry-run（W3 ⑩）

Status: implemented

## Problem

sql/functions/ 18 个（实 17 个 .sql）CREATE OR REPLACE FUNCTION 文件是部署源，但无部署
通道——README 承诺的"先 dry-run diff 后 apply"脚本不存在。难点在 diff 语义：
`pg_get_functiondef` 返回**规范形**（补 schema 限定、`INT`→`integer`、`$$`→`$function$`、
重排子句布局），源文件与库内定义即使语义相同也必然字节不同——裸文本 diff 恒报差异，
不可用（2026-08-20 以 card_class.sql 实测确认）。

## Decision

`scripts/apply_sql_functions.py`：**事务回滚式 dry-run**（默认）——每文件在事务内
`BEGIN → 读 pg_proc 规范形(before) → 试执行文件 → 再读(after) → ROLLBACK`，零副作用；
按 after/before 比较分类 CURRENT / UPDATE（库内有但定义将变）/ CREATE（库中缺失）。
`--apply` 对非 CURRENT 文件同流程但 commit。函数名从文件正则解析（去 schema 限定，
按 proname 匹配全部重载）。README 补用法。活库实测：17 文件全 CURRENT（回滚后复核
无副作用）。parse_function_name 单测 3 条。

## Alternatives considered

**裸文本 diff。** pg_get_functiondef 规范化使语义相同的定义也字节不同——恒假阳性，
已实测否决。

**解析签名后 to_regprocedure 精确匹配。** 需解析参数类型列表，复杂度不成比例；
这些函数无重载，proname 匹配足够。

**不用事务，先备份再还原。** 回滚是数据库给的原语，自制备份是重新发明且更脆。

## Consequences

部署通道闭环：改 functions 文件 → dry-run 看分类 → --apply；幂等（CURRENT 跳过）。
约束: dry-run 的 UPDATE 判定基于规范形，语义相同但书写不同的文件会被判 CURRENT
（这是特性：书写风格漂移不触发部署）；依赖活库连接（trust 本地，无凭据问题）。
