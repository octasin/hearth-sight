# Decision: 搜索两遍解析架构，lark 否决，手写扫描

Status: implemented

## Problem

类自然语言搜索语法（`&`=AND、空格=OR、`"..."`/`「...」`边界保护、
`左值:右值` 字段单元）需要解析器：一次性 lark 文法 vs 手写两遍解析。

## Decision

**两遍解析**：第一遍前端 `splitByTopLevel()` 只做物理切割（`&`/空格，
引号内原样保留），发原始字符串分组；第二遍后端全权语义——`_classify`
找顶层冒号定 fulltext/field、判定 scope/嵌套/未闭合，字段名走四层注册表
查找链（tag → card_asset → composite → special，每步命中即停，每请求直查
TomlStore 单例），值格式按左值类型解析，SQL builder 按 source 分派。

配套语义：未知字段整条剔除不降级 fulltext；chip 禁用语义=parse 验证全部
（含 disabled）、cards 只查 enabled，Response 只返 `rejected_at`；逐单元
错误恢复（坏单元标红不打断整句）。

## Alternatives considered

**lark 文法解析。** 否决（用户一手理由，2026-08-22 修正入档）：①文法层
**无法表达"左值约束右值合法性"的上下文依赖**——右值的合法形式由左值查得
的字段类型决定，这是跨 LHS→RHS 的类型约束，lark 文法写不出来；②拆成两遍
后单遍解析压力骤降，结构语法只剩"找顶层冒号 + LHS 方向箭头"两件事，手写
扫描（`_find_top_colon()` 等 while 循环）足够，lark 的优势无处发挥。lark
本身是好评工具，此处属于可惜但用不上。（旧记忆"要预处理不如不要 lark"
系转述失真，弃用。）

**FieldDef 中间层。** 已删：字段定义不驻内存对象，每请求直查四个 TomlStore
单例，省一层同步。

## Consequences

手写解析器 ~35μs/unit；结构演进自由（后续 tokenizer.py 拆分、sql_builder
包化均无文法迁移成本）。lark 路线关闭但不设防——若语法复杂度回升
（嵌套括号、运算符优先级）可重开。

来源: _import/claude-memory/project/project_search_lark_redesign.md
（2026-08-22 回填；用户确认架构记述属实并修正 lark 否决理由为其一手版本；
现状核对：lark 在 src 全树零命中、search_old 已删、四层 lookup 与 chip
语义在世）
