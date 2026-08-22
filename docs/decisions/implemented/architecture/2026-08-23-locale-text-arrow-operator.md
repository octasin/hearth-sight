# Decision: locale_text 查询访问统一为 ->> 操作符（locale_get）

Status: implemented

## Problem

locale_text 复合列的字段访问点路径 `(col)."zhCN"` 有双层陷阱：字段名必须
双引号（未加引号被 SQL 折叠小写报 `未找到字段 "zhcn"`，2026-08-20 实测；
单引号则成字符串字面量，2026-08-22 实发）；且复合列必须带括号 `(col).f`，
漏括号报 `对于表 m_name 丢失FROM子句项`（更迷惑）。受伤面不止 psql 手查
（两次判例场景）：**新代码作者（新 agent 会话）在模仿现有代码前凭直觉写
SQL，同样先踩一遍**。括号陷阱是 PG 语法本质，结构上消除不了——只能靠
包装形态把两层一起包掉。

## Decision

**locale_get 函数 + `->>` 操作符（`sql/functions/locale_get.sql`）为全仓
唯一查询访问形态**（2026-08-23 替换落地）：

- 写法 `col ->> 'zhCN'`，与 jsonb `->>` 同构：单引号 locale（保持 enUS/zhCN
  外部代号写法）、免括号、未知 locale 返回 NULL（同 jsonb 错 key 语义）。
- 底座函数 CASE 14 分支是引号纪律的唯一所在地；操作符按
  `(locale_text, text)` 签名重载，与 jsonb 的 `->>` 互不冲突。
- 三层防线：AGENTS.md「进入项目先看」索引行 → pg-pitfalls「SQL 手查按语言
  筛选」规范节（判例保留原写法）→ verify_repo `check_locale_dot_paths`
  grep 门禁拦截点路径回潮（白名单外新增需改本 decision）。
- GIN trgm 表达式索引定义**保留点路径**（白名单
  `src/pipeline/card_asset_data/main.py`）：操作符内联后表达式树与点路径
  索引精确匹配（实测），纯文本统一不抵 322 分区全量重建成本。
- 类型定义（sql/types/locale_text.sql）、LOCALES 常量、register_composite
  caster、Python namedtuple 属性访问全部不动。

替换范围：sql/functions/ 16 文件 106 处 + src/ 显式与 f-string 模板 24 处
+ tests 断言 1 处 + specs/判例文档随动。

验证（2026-08-23 全部实跑）：planner 将 `LANGUAGE sql` + `IMMUTABLE` 函数
内联——操作符形式与点路径查询计划逐字相同（520 万行 card_asset_data 热缓存
2126ms vs 2098ms 噪声级）；GIN 场景 322 分区对称全走 Bitmap Index Scan；
16 个 PG 函数替换前后全量输出 md5 逐字节一致（14 视图各 35713 行 +
card_class/card_race_names 200 样本）；pytest 1272 passed；verify_repo 0 违规。

## Alternatives considered

**字段名小写化（类型字段改 zhcn 免引号）。** 实测为陷阱反转而非消除：按
外部惯例写 `(col)."zhCN"`（带引号保真大小写）报同样形式的错；pg-pitfalls
既有教导（"必须双引号"）在新世界反向误导。且 enUS/zhCN 是游戏文件/管线/
config 的外部写法，库内字段名与之永久割裂；LOCALES 常量双用途（外部代号 +
SQL 字段名）必须拆分，`getattr(val, loc, "")` 漏改一处即静默返回空值；
ALTER TYPE RENAME ×14 全类型迁移。波及最大、买到的最少——败。

**纯函数名 locale_get(col, 'zhCN')（无操作符）。** 语义与实测结论相同，但
抗忘记性差：没有人（或新会话）凭直觉想起一个自定义函数名，而 jsonb `->>`
的肌肉记忆是 PG 用户共有的。函数保留为操作符底座，不单独暴露——败。

**下限方案（维持现状 + pg-pitfalls 记载防线）。** 报错响亮、文档可自愈，
但防线护不住「新代码作者模仿参照前凭直觉写」的场景——判例已从手查蔓延到
新写代码的预期。防线只能降频不能消除——败。

**视图平铺（每表展开 locale 列）。** 表多（card_asset_data/card_text/
tag_enum/keyword_text…）× 14 locale，视图爆炸；且消费 SQL 逐视图改写，
波及不小于本方案而无内联保证——败（未原型）。

## Consequences

买到的：第一直觉命中（jsonb 同构）+ 免括号免双引号 + locale 保持外部写法 +
内联零运行时开销（实测）+ 索引零重建（实测）+ 类型/常量/caster 零波及。

付出的：新增唯一维护点 locale_get（CASE 14 分支）；**内联前提约束——函数
必须保持 `LANGUAGE sql` + `IMMUTABLE`，改 plpgsql 即退化为逐行真调用且
表达式索引失配**（写进部署源头注释）；apply_sql_functions 按函数定义 diff
分类，操作符被单独删除时不自动重建（接受，操作符无单独 drift 场景）；
`||` 拼接链中**左邻 `||` 的项必须加括号**（`'a' || x ->> 'l'` 左结合
先算 `'a' || x` 报类型错；右邻安全）——其余上下文（SELECT 项、ILIKE、
函数实参、IS NOT NULL、ORDER BY）裸写，与 pg-pitfalls 规范示例一致
（2026-08-23 同日收紧：初版防御性全带括号，用户复核后改为仅必要处）。

参照背书：dsh 根 AGENTS.md「Defensive patterns」节（一句话索引 + 细则下沉
到专门文件）与 doc-sync 机械门禁；pika START_HERE→AGENT_INSTALL 索引下沉
与 CAS 校验——「先读 Y 文件」防不知道，机械门禁防忘记。判例存
docs/notes/reference-projects.md。

来源: todo/2026-08-22-locale-text-quote-trap.md（question 卡三轮讨论收敛，
用户裁定消除并采纳操作符形态；卡片按完成即删处理）
