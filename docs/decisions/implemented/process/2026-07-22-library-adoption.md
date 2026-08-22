# Decision: 第三方库采用/放弃判例——解多大比例的问题才是采用标准

Status: implemented

## Problem

"手搓→标准库"修复完成后（TOML/SQL/pathlib），进一步扫描第三方库
替代手搓代码的机会（2026-07-22），需要逐个裁决采用与否。

## Decision

**采用**：jinja2（card_text/_report.py 170+ 行 f-string HTML 报告 →
模板+自动转义）；graphlib.TopologicalSorter（手写 Kahn 拓扑 25→7 行）；
argparse（run/inspect.py 手写 argv 迭代 → 自动 --help/类型校验）。

**放弃**：protobuf——product.db 无 .proto schema，protobuf 库需 schema
才能反序列化，公开 API 无 schema-less 字段编号路径遍历能力，125 行
wire format 手搓 walker 按公开规范工作正常；tree-sitter +
tree-sitter-c-sharp——只能替换 ~106 行字符串/注释状态机，~150 行
作用域检测逻辑仍需保留，为 1/3 的收益引入完整 C# parser 不值。

**核心判准（关键教训）**：库的引入必须评估"这个库能解决我多大比例
的问题"——**只解决子问题一小部分的库是负资产**：余下逻辑仍要手写，
外加新依赖的接缝成本。

lark 当时记 TODO 挂起，后由 2026-07-30 两遍解析决策收尾否决（文法
表达不出左值→右值类型依赖）。

**总立场（用户 2026-08-22 补述，权威口径）**：比例判准是成本核算
手段而非守门立场——**能方便解决问题的库，可以商量着引入；造轮子
之前应主动找找有没有相关库**（lark 正是主动搜索的产物，虽最终因
文法表达力落选）；以及**库不用了要及时退掉**（pillow 判例）。

## Alternatives considered

**见 Decision 逐条**——每条采用/放弃即一对备选裁决，输因均记录在案。

## Consequences

pillow 顺带清出（已装未用）。未来候选库先过"比例判准"再评估细节。

来源: _import/claude-memory/project/project_library_scan_opportunities_20260722.md
（2026-08-22 回填，P4-⑨①；现状核对：jinja2/graphlib 在用、
protobuf/tree-sitter 不在依赖 ✓）
