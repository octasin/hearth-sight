# injector — IL 注入工具开发笔记

> **2026-07-07 重构**：从 IL 克隆切换到 Bootstrap + Plugin 架构。Cecil 只生成 ~60 条 IL 的 Bootstrap，AlphaTool 本体编译为独立 DLL 由 `Assembly.Load` 加载。注入表面积削减 99%。

## 当前方案：Bootstrap + Plugin（直接 IL 生成）

```
injector.exe (Cecil, ~1200 行)
  ├── InjectAlphaToolLoader: 生成 AlphaToolLoader Bootstrap 类（直接 IL）
  ├── InjectCallSite: HearthstoneApplication.Awake() + call Init()
  └── PatchAntiCheatUrl: URL 字符串替换
```

不再从 reference.dll 克隆 IL。不克隆任何类型。AlphaToolRuntime.dll 单独编译（编译目标：游戏 mscorlib）。

## 故障排查

常见失败模式速查表见 `troubleshooting.md`。遇到渲染/注入问题时先扫一遍。

## 运行时诊断

游戏日志分布在两个位置：

### Unity 引擎日志（`%LocalAppData%Low\Blizzard Entertainment\Hearthstone\`）

即 `C:\Users\<用户名>\AppData\LocalLow\Blizzard Entertainment\Hearthstone\`

| 文件 | 用途 |
|------|------|
| `Player.log` | 当前/最近一次运行的完整引擎日志。包含所有 Unity 输出——C# 异常、资源加载错误、崩溃栈、`[inject]` 追踪日志。**排查 crash 的首选文件** |
| `Player-prev.log` | 上一次运行的引擎日志（Unity 启动时自动将旧的 Player.log 重命名为此） |

### 游戏日志目录（`D:\game\Hearthstone\Logs\`）

每次启动在 `Logs\Hearthstone_YYYY_MM_DD_HH_MM_SS\` 下生成独立子目录：

| 文件 | 用途 |
|------|------|
| `Hearthstone.log` | 游戏主日志，含 `[inject]` 前缀的 AlphaTool 详细日志（比 AlphaTool.log 更详细，包含每条 cardID、RenderAndSaveImpl 参数、错误信息） |
| `AlphaTool.log` | AlphaTool 简化日志（仅进度计数 + cardID） |
| `ExceptionReporter.log` | 报告 **上一次** 运行的崩溃（来自 Player-prev.log），非当前运行 |

### 诊断操作

搜索 `[inject]` 查看 AlphaTool 追踪日志：
```
grep "\[inject\]" Player.log
```

如果游戏 crash 后重启，`Player.log` 被覆盖为新的空日志，crash 信息已移到 `Player-prev.log`。排查 crash 时两者都要看。

## 目录结构

```
tools/src/injector/
├── injector.csproj     # .NET 10.0, 依赖 Mono.Cecil 0.11.6
├── Program.cs          # 入口/编排/WriteOutput (~130行)
├── Bootstrap.cs        # AlphaToolLoader IL 直接生成
├── Patches.cs          # 游戏补丁 (CallSite/Offline/AntiCheat)
├── CecilHelper.cs      # Mono.Cecil 类型/方法解析 + netstandard 重映射
├── RuntimeFixer.cs     # Runtime DLL 修复 + --dump-refs 诊断
├── test.py             # 一键测试管线
├── CLAUDE.md           # 本文件
└── BootstrapStub/      # Bootstrap C# 参考源码（注入器不编译此目录）
```

## 构建与部署

### 一键测试管线

```bash
# 默认：读取 .last_backup.toml 还原最新备份 → 构建 → 部署 → 注入
uv run python tools/src/injector/test.py

# 跳过还原（对当前游戏 DLL 直接注入）
uv run python tools/src/injector/test.py --no-restore

# 指定备份目录
uv run python tools/src/injector/test.py --restore store/backups/36.0.3.49395_2026-07-07
```

注入完成后跑冒烟测试：

```bash
uv run python tools/src/injected/smoke_test.py
```

### 手动步骤

```bash
# 1. 编译 AlphaToolRuntime.dll
cd tools/src/AlphaToolRuntime
rm -rf bin obj
dotnet build -c Release
cp bin/Release/netstandard2.0/AlphaToolRuntime.dll <游戏根目录>/

# 2. 编译注入器
cd tools/src/injector
rm -rf bin obj
dotnet build -c Release -r win-x64
cp bin/Release/net10.0/win-x64/injector.exe ../../bin/injector.exe
cp bin/Release/net10.0/win-x64/injector.dll ../../bin/injector.dll

# 3. 注入
tools/bin/injector.exe --verbose <游戏目录>/Hearthstone_Data/Managed/Assembly-CSharp.dll
```

不要用 `dotnet publish --self-contained`。自包含发布在引入新代码后有概率产出过时 binary，clean + rebuild 也不可靠。用框架依赖的 `dotnet build -r win-x64` 是稳定的。
```

## 冒烟测试

**每次修改注入链（Bootstrap、injected/、injector/）后必须跑冒烟测试**。

```bash
# 1. 注入测试（还原 → 构建 → 部署 → 注入）
uv run python tools/src/injector/test.py

# 2. 冒烟测试（启动游戏 → 截图 → 审查）
uv run python tools/src/injected/smoke_test.py
```

详细测试卡牌列表和判定标准见 `tools/src/injected/CLAUDE.md`。
