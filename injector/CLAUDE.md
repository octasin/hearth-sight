# injector — IL 注入工具开发笔记

> **2026-07-07 重构**：从 IL 克隆切换到 Bootstrap + Plugin 架构。Cecil 只生成 ~60 条 IL 的 Bootstrap，AlphaTool 本体编译为独立 DLL 由 `Assembly.Load` 加载。注入表面积削减 99%。

## 当前方案：Bootstrap + Plugin（直接 IL 生成）

```
injector.exe (Cecil, ~470 行)
  ├── InjectAlphaToolLoader: 生成 AlphaToolLoader Bootstrap 类（直接 IL）
  ├── InjectCallSite: HearthstoneApplication.Awake() + call Init()
  └── PatchAntiCheatUrl: URL 字符串替换
```

不再从 reference.dll 克隆 IL。不克隆任何类型。AlphaToolRuntime.dll 单独编译（编译目标：游戏 mscorlib）。

## 旧方案：IL 克隆（已废弃，历史参考）

以下为 2026-07-07 之前的 IL 克隆方案记录，保留作为踩坑参考。

### 旧管线

```
参考 DLL (修改后) ──→ Mono.Cecil ──→ 目标 DLL (新版原版)
                        │
                        ├─ CloneTypeDef: 深克隆类型（接口、泛参、字段、属性、事件、方法、嵌套类型）
                        ├─ CloneMethodDef: 克隆方法签名 + 泛参 + P/Invoke + Overrides + Body
                        ├─ CloneMethodBody: 两趟 IL 扫描（创建 + 分支修正）
                        ├─ CloneInstruction: 11 种操作数分派，ImportTypeSafe/ImportMethodSafe
                        └─ ImportReference: 将参考 DLL 的类型引用重映射到目标 DLL
```

### 跨版本的关键：ImportReference 重映射

注入的代码引用的不是"某个特定 DLL"，而是炉石自身的类型——`EntityDef`、`SceneMgr`、`Dbf<T>`等。

```csharp
// Cecil 按名称匹配，不依赖旧版 DLL 的模块标识
var fieldType = targetModule.ImportReference(sourceField.FieldType);
// 参考 DLL 里的 EntityDef → 目标 DLL 里的 EntityDef（同名即匹配）
```

### 四个踩过的坑（IL 克隆时代）

#### 1. 泛型参数必须先于返回类型注册
#### 2. 分支指令占位符不能丢掉操作码
#### 3. PInvokeInfo 必须克隆
#### 4. Overrides（接口方法映射）必须克隆

（详细代码示例见旧版本文档）

## 运行时诊断

游戏日志位置：
```
%AppData%\..\LocalLow\Blizzard Entertainment\Hearthstone\Player.log
```

搜索 `[inject]` 查看 AlphaTool 追踪日志。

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
# 完整流程：构建 → 部署 → 注入 → 冒烟测试
uv run python tools/src/injector/test.py

# 从备份还原 DLL 再走全流程
uv run python tools/src/injector/test.py --restore store/backups/36.0.3.49395_2026-07-07

# 仅冒烟测试（跳过构建/部署/注入）
uv run python tools/src/injector/test.py --smoke-only

# 仅构建/部署/注入（不跑冒烟测试）
uv run python tools/src/injector/test.py --inject-only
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
# 一键全流程（推荐）
uv run python tools/src/injector/test.py

# 或单独跑冒烟测试
uv run python tools/src/injected/smoke_test.py
```

脚本自动：编译 AlphaToolRuntime.dll → 部署到游戏目录 → 注入 → 启动游戏 → 等待退出 → 检查 9 张 PNG + Player.log + .batch_start → 生成 HTML 审查页 → 打开浏览器。

详细测试卡牌列表和判定标准见 `tools/src/injected/CLAUDE.md`。
