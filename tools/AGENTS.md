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
src/card_image/render.py）已指向本布局。统一构建 + 拷贝 + MANIFEST 出处见 `tools/build.py`
（W3 ①）。

## 源码布局（扁平，无 src/ 中间层）

```
tools/
├── enum_extractor/     # 独立工具：GAME_TAG 等枚举提取
├── injector/           # 注入子系统（三件套之一）：IL 注入器 + BootstrapStub
├── AlphaToolRuntime/   # 注入子系统（三件套之二）：宿主编译单元，产 AlphaToolRuntime.dll
├── alphatool/          # 注入子系统（三件套之三）：注入体源码，Compile 链接进上者
└── build.py            # 统一构建 + 拷贝 + bin/MANIFEST.toml 出处戳
```

> 定性：injector + AlphaToolRuntime + alphatool 合起来才是**一个工具**（注入子系统）——
> alphatool 源码编译进 AlphaToolRuntime.dll（对着游戏 BCL），injector 把该 DLL 的入口
> 注入 Assembly-CSharp.dll；三件缺一不可，目录平级仅为布局，非工具边界。
> bin/ 的 alphatool/injector 两目录是**部署功能性拆分**（DLL 拷去游戏根、exe 留盘），
> 亦非工具身份。
