# tools/ — 工具

项目长期维护的正式工具。每个工具都有明确的设计意图、固定的输入输出接口。

**什么放这里**：
- 有 spec 或设计文档的工具
- 长期维护、跨版本使用的工具
- 人直接执行的独立工具（非 src/ 管道的一部分）

**什么不放这里**：
- 临时导入/一次性转换脚本 → `lab/sandbox/`
- 实验性代码 → `lab/sandbox/`
- 辅助 AI 写代码用的中间脚本 → `lab/sandbox/`

**不确定时**：默认放 `lab/sandbox/`，稳定后再迁入。

## bin/ — 编译产物（按工具分目录，各自携带依赖）

```
bin/
├── enum_extractor/   # exe + dll + deps/runtimeconfig + Mono.Cecil*.dll
├── injector/         # 同构，自含 Cecil
└── alphatool/        # AlphaToolRuntime.dll（部署到游戏根目录的那份）
```

一应用一目录、依赖随行，不拍平混放。消费方路径（src/infra/enum_extractor.py、
src/card_image/render.py）已指向本布局。统一构建 + 拷贝 + MANIFEST 出处见 W3 工具链
正式化剩余项（tools/src 扁平化、injected→alphatool 归位、build.py）。

## src/ — 工具源码

每个工具一个子目录，包含源码和项目文件。

> **注意**：`tools/src/` 有独立的 git 仓库（`tools/src/.git`），与项目根目录（无 git）隔离。提交时需 `cd tools/src && git commit`。
