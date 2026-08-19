# specs/ — 系统现状

描述系统**当前形态**：管线各 step、schema、web、infra、C# 工具链。一律现在时；计划不写在这里。

- 组织：`pipeline/<step>/spec.md`、`schema/{config,artifact,pg}/`、`web/`、`infra/`、`tools/`
- 纪律：改代码的同一提交同步对应 spec；表结构以 DDL 对账脚本为准绳
- （P2 迁入旧 specs 内容并修已确认漂移；P4 起内嵌"设计决策"段迁往 decisions/）
