# injector — DLL 注入工具

将 AlphaTool 注入游戏 DLL。Bootstrap + Plugin 架构：Cecil 生成 ~60 条 IL 的 Bootstrap → 运行时 `Assembly.Load` 加载独立编译的 AlphaToolRuntime.dll。

## 架构：Bootstrap + Plugin

```
injector.exe (Cecil, ~1200 行)
  │
  ├── [1] 注入 AlphaToolLoader Bootstrap 类（直接 IL 生成，零类型克隆）
  │       ├── Init(): 检测 -offline → Assembly.Load(AlphaToolRuntime.dll) → AddComponent
  │       └── s_offlineRequested 字段
  │
  ├── [2] HearthstoneApplication.Awake() 开头插入 call AlphaToolLoader.Init()
  │       若 Awake 不存在或方法体为空 → 降级到 Start()
  │
  ├── [3] QueueStartupJobs 注入离线 guard——s_offlineRequested 时跳过 BattleNet 登录 job
  │
  └── [4] AntiCheatManager URL 字符串替换
        │
AlphaToolRuntime.dll（dotnet build，编译目标为游戏 mscorlib）
  ├── AlphaTool.cs       批量渲染主控 MonoBehaviour（partial class，11 文件）
  └── SnapshotCamera.cs  截图工具
```

**核心优势**：注入表面积从 ~5000 行等效 IL 削减到 ~60 条 IL。AlphaTool 本体作为 C# 源码编译，跨版本 API 变更从运行时崩溃变成编译期错误（精确行号）。

Bootstrap CLI 参数：`--dry-run`（校验不写入）、`--verify`（检查已注入 DLL）、`--dump-refs`（诊断 netstandard 引用）。

AlphaToolLoader 的 IL 有对应的 C# 参考存根：`tools/injector/BootstrapStub/AlphaToolLoader.cs`（不编译，仅供阅读理解注入结构；修改 Bootstrap.cs 需同步更新）。

## 输入输出

| | 路径 | 说明 |
|------|------|------|
| 输入 — 目标 DLL | 游戏目录 `Assembly-CSharp.dll` | 未修改的原始 DLL |
| 输入 — AlphaToolRuntime.dll | 游戏根目录 `AlphaToolRuntime.dll` | Bootstrap 运行时加载 |
| 输出 | 覆盖游戏目录 `Assembly-CSharp.dll` | |

**不再需要 `artifacts/reference.dll`**。注入内容是直接生成的 IL + 独立编译的 DLL，不依赖旧版 patched DLL。

## 处理步骤

```
[0/3] FixRuntimeDll      → 递归遍历类型树，将 netstandard 类型引用重映射到游戏 BCL
[1/3] Loading assembly   → Mono.Cecil 加载目标 DLL
[2/3] Inject + Patch     → Bootstrap 类注入 + Awake/Start 调用点 + 离线 guard + 反作弊 URL
[3/3] Write output       → 写 tmp → File.Replace 原子替换，锁冲突重试（5 次指数退避）
```

### 步骤 0：FixRuntimeDll

AlphaToolRuntime.dll 编译目标为游戏 mscorlib（`<NoStdLib>true</NoStdLib>`），正常情况下不产生 netstandard 引用。此步骤检查并递归重映射所有残留引用。重映射失败时 **fatal**（指明失败类型名），不静默保留（否则导致运行时 TypeLoadException）。

### 步骤 1：Bootstrap 注入（InjectAlphaToolLoader）

在目标 DLL 中创建 `AlphaToolLoader` 类（public static），直接 IL 生成：

| 成员 | 说明 |
|------|------|
| `s_loaded` (bool) | 防重复加载 |
| `s_offlineRequested` (bool) | 离线模式标记 |
| `Init()` | 检测 `-offline` → `Assembly.Load(byte[], byte[])` → `GetType("AlphaTool")` → `new GameObject` → `AddComponent(Type)` |

关键决策：
- `AddComponent(Type)` 替代 `GetMethod().Invoke()` — 避免 callvirt 元数据 token 问题
- `Assembly.Load(byte[], byte[])` — 游戏 mscorlib 只有此重载，无 `Load(byte[])`
- Bootstrap 自身引用零个 Hearthstone 内部类型，对游戏版本免疫

### 步骤 2：调用点注入（InjectCallSite）

在 `HearthstoneApplication.Awake()` 第一条指令前插入 `call AlphaToolLoader.Init()`。若 Awake 不存在或方法体为空，降级到 `Start()`。两者都不可用 → **fatal**。

幂等性：若第一条指令已经是 `call Init()` 则跳过。

### 步骤 3：离线 guard（InjectOfflineCheck）

在 `HearthstoneApplication.QueueStartupJobs` 中 BattleNet 登录 job 前插入 `if (s_offlineRequested) return;`。所有服务初始化 job 保持运行，仅跳过登录。

### 步骤 4：反作弊 URL（PatchAntiCheatUrl）

扫描 `AntiCheatManager` 中所有 `ldstr` 指令，替换反作弊域名。

## 错误处理原则

注入过程区分三级响应：

| 级别 | 条件 | 语义 |
|------|------|------|
| **fatal** | 核心注入目标缺失（类型/方法找不到、netstandard 重映射失败） | 立即退出非零码，错误消息指明具体缺失项 |
| **warn** | 可选功能无法注入（离线 guard 定位失败、AlphaToolRuntime.dll 不存在） | 输出 warn 继续，不影响核心功能 |
| **skip** | 已注入（幂等检测） | 静默跳过 |

## 构建

```bash
# 1. 编译 AlphaToolRuntime.dll（编译目标：游戏 mscorlib）
cd tools/AlphaToolRuntime
rm -rf bin obj
dotnet build -c Release

# 2. 编译注入器
cd tools/injector
rm -rf bin obj
dotnet build -c Release -r win-x64
cp bin/Release/net10.0/win-x64/injector.exe ../../bin/injector.exe
cp bin/Release/net10.0/win-x64/injector.dll ../../bin/injector.dll

# 3. 部署 + 注入
cp tools/AlphaToolRuntime/bin/Release/netstandard2.0/AlphaToolRuntime.dll <游戏根目录>/
tools/bin/injector/injector.exe --verbose <游戏目录>/Hearthstone_Data/Managed/Assembly-CSharp.dll
```

## F2 加速切换（2026-08-05，路线 A）

直接 IL 注入 `BaseUI.HandleKeyboardInput` 挂 F2 热键，游戏内 1x↔2x↔4x↔8x
循环切换。路线 A（直接 IL 注入）经六轮 Mono IL 验证器修正实现零
InvalidProgramException（登录与切换均干净）——验证器修正史见 git。

## 运行时验证

游戏日志：`%AppData%\..\LocalLow\Blizzard Entertainment\Hearthstone\Player.log`，搜索 `[inject]`。

冒烟测试：注入后写 `change_card.json`，用 `-offline -launch -autoexport -export-delay 2` 启动游戏，检查 PNG 产出。

## 已知限制

- **离线登录不完整**：游戏仍会尝试登录（失败），但不影响渲染。离线模式的核心（跳过登录）由 QueueStartupJobs guard + AlphaTool 主动 init DefLoader 共同实现。
