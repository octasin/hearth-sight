# run/ — 入口脚本

运行 `src/` 中生产代码的 Windows 批处理包装。**run/ 只放 .cmd 和 CLAUDE.md，不放 .py。要写 Python 入口文件就去 src/run/。**

每个 `.cmd` 文件：
1. `cd /d` 到项目根目录
2. 调用 `uv run python -m src.run.<name>` 执行对应入口

Python 入口点在 `src/run/` 下，是薄封装——只做 import + 调用业务模块的 `main()` 函数。`src/` 中的业务模块仅提供函数（零件），不直接可执行。

## 管道入口

`pipeline.cmd` 是**唯一的管道执行入口**——跑编排器，按依赖顺序执行所有 asset step。不存在单个 asset 的独立 .cmd 包装。

需要单独重跑某个 step 时，直接用命令行：
```
uv run python -m src.run.card_tag
```

## 其他 .cmd

`check_pg.cmd` — PG 连接诊断工具，不属于管道。内联 Python 一行脚本，无对应 `src.run` 模块。

## 与 tools/ 的区别

- **run/** — 跑本项目 `src/` 的脚本（ETL、build、启动服务等）
- **tools/** — 独立外部工具及其源码（如 DLL 注入器），不依赖 `src/`
