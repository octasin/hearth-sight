# Decision: todo 面板人读视图——gen_todo --html 渲染到 tmp_output/，run/todo.cmd 一键打开

Status: implemented

## Problem

todo/ 卡片区一卡一文件是存储权威（verify 门禁挂在其上），但阅读要逐个打开文件；
TODO.md 虽是生成视图，却只列标题链接——是目录不是视图。开局定向（现在在干什么、判据是什么）
需要在 ≤15 张短命卡上一屏读完，"点开五个文件"的摩擦真实存在。

## Decision

gen_todo.py 新增 `--html` 模式：jinja2 模板（`scripts/todo_view.html.j2`）把卡片全部
`##` 节（目标/判据/关联，question 的 问题/卡点/解锁条件）内联渲染为单页 HTML，
输出 `tmp_output/todo.html`——固定路径、每次覆盖写、不进 git。入口链
`run/todo.cmd → src/run/todo.py`：每次运行先重扫描 todo/ 再渲染再打开（os.startfile），
新鲜度由"开即重生成"构造保证，无过期可言。正文中实际存在的仓库内路径渲染为
file:// 链接；模板 autoescape。jinja2 延迟导入——verify_repo 用系统 python 导入
gen_todo 做视图比对，不能因 venv 依赖炸门禁。TODO.md 保持薄视图不动（agent/终端入口），
其 verify 比对字节不变。

## Alternatives considered

**python 退出时删除临时文件（用户初案）。** os.startfile 立即返回、浏览器异步读文件，
退出即删有竞态（偶发白页），且 F5/恢复标签页即死链；删除换来的只是磁盘无残留，
代价是把视图变一次性。改为固定路径覆盖写，两次运行之间残留无害。

**%TEMP% 或 artifacts/ 放临时文件。** %TEMP% 仓外不自文档、依赖 OS 临时目录卫生；
artifacts/ 的定性是有保留价值的再生产物（版本/run 寻址后找回仍有用），临时视图的价值
只到下次重生成——被用户否决。tmp_output/ 目录名显性标记临时（git-ignore）。

**胖 TODO.md（正文内联进 markdown 视图）。** 最便宜、agent 与终端同受益，但阅读体验
受终端/编辑器限制；最终取其分层思想（存储不动、视图增强）而把人类阅读面放 HTML。

**提交 HTML 进 git。** 每次改卡一坨不可读 diff，且新增"忘了重新生成"腐败源；
不提交则永不腐烂，重生成即刷新。

**微型本地 http server（进程活着视图活着，每次请求现扫描）。** "退出即消失"的严格语义，
但为 ≤15 张卡的面板常驻进程与端口不值；需要时可在现结构上加，不推翻本决策。

**复活单文件 TODO（glossary retired 判例）。** 存储与视图混在一处手改，卡片规则
（判据/保鲜/上限/完成即删）无落点——被废的形式不复活，本决策是生成视图的增强。

## Consequences

- 人类阅读入口从"点五个文件"变为 run/todo.cmd 一键单页；agent/终端继续读 TODO.md；
  一个权威（todo/ 卡片）两个渲染（薄 md、富 HTML）。
- F5 显示的是上次打开时的快照，看新状态重跑 run/todo.cmd——机制防过期，不靠纪律。
- tmp_output/ 成为首个显性临时区。它与 artifacts/ 的边界判据（保留价值而非可再生性）
  已在讨论中提出，尚未正式化——拍板后进 AGENTS.md 区域表。
- 约束: os.startfile 是 Windows 路径，非 Windows 走 webbrowser 兜底未实测；
  jinja2 依赖项目 venv（uv run 链路内必有）。
