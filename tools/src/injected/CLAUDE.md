# tools/src/injected/ — DLL 注入载荷源码

人手编写的 C# 代码，**编译为 `AlphaToolRuntime.dll`**（`tools/src/AlphaToolRuntime/AlphaToolRuntime.csproj`），由 Bootstrap（injector 注入到游戏 DLL 的 AlphaToolLoader）在运行时 `Assembly.Load` 加载。

## 当前状态

**这些 .cs 文件即编译入口。** 2026-07-07 重构后，注入架构从 IL 克隆切换到 Bootstrap + Plugin：

```
tools/src/injected/*.cs          — 人手维护的源码（本目录）
        │
        ▼ dotnet build（编译目标：游戏 mscorlib）
AlphaToolRuntime.dll             — 独立 DLL，部署到游戏根目录
        │
        ▼ Assembly.Load（运行时，由 Bootstrap 加载）
游戏进程内的 AlphaTool           — MonoBehaviour，Unity 调用 Awake/Start
```

不再需要 `store/reference.dll`。

## 文件

`AlphaTool` 用 C# `partial class` 拆分为 11 个文件，编译结果完全不变：

| 文件 | 说明 |
|------|------|
| `AlphaTool.cs` | 入口 — using、类声明、生命周期（Awake/Start/Get/OnDestroy）、字段、GetConfig/ReadJSON/SanitizeFilename、控制台、OnGUI |
| `AlphaTool.Logger.cs` | InitLogger + Debug() |
| `AlphaTool.Renderer.cs` | CreateActor + RenderAndSave 重载 + RenderAndSaveImpl + RenderDynamicAndSaveImpl |
| `AlphaTool.Pipeline.cs` | GetBool/GetInt/GetEnum/GetFloat/GetString + DumpAllCardIds + ImportJsonSelectAndRun |
| `AlphaTool.Browser.cs` | Debug Browser — ShowDebugBrowser + 全部 DebugUI_* 方法 + 筛选器初始化 |
| `AlphaTool.Batch.cs` | Batch Uploader — BatchUpdate + HTTP 请求 + BuildCardJson + RenderCardImage |
| `AlphaTool.Toolbar.cs` | ShowPersistentToolbar + Update + AddToolbarButton |
| `AlphaTool.Frames.cs` | LoadCustomFrames + ApplyCustomFrame |
| `AlphaTool.Dialog.cs` | Win32 文件对话框 — OpenFileName struct + ShowOpenFileDialog |
| `AlphaTool.Types.cs` | 内部类 — DebugUILabelMeta / CardListItemMeta / BatchImageJob |
| `SnapshotCamera.cs` | 截图工具 MonoBehaviour（独立类） |

## 编译

编译目标为游戏 Mono 的 mscorlib（非 netstandard reference assemblies），确保运行时零 netstandard 引用：

```bash
cd tools/src/AlphaToolRuntime
rm -rf bin obj
dotnet build -c Release
cp bin/Release/netstandard2.0/AlphaToolRuntime.dll <游戏根目录>/
```

csproj 关键配置：
- `<NoStdLib>true</NoStdLib>` + `<DisableImplicitFrameworkReferences>true</DisableImplicitFrameworkReferences>`
- 手动引用游戏 `mscorlib.dll` / `System.dll` / `System.Core.dll`
- 引用游戏 `Assembly-CSharp.dll`（获取 DefLoader、SceneMgr 等类型）

## 与 Bootstrap 的关系

`tools/src/injector/BootstrapStub/AlphaToolLoader.cs` — AlphaToolLoader 的 C# 参考存根（注入器用直接 IL 生成等价代码，不编译此文件）。实际 IL 生成逻辑在 `tools/src/injector/Bootstrap.cs`。

运行时链路：
```
HearthstoneApplication.Awake()
  → AlphaToolLoader.Init()           [Cecil 注入的 IL]
    → 检测 -offline 命令行参数
    → Assembly.Load(byte[], byte[])   [加载 AlphaToolRuntime.dll]
    → GetType("AlphaTool")
    → new GameObject + AddComponent
    → Unity 调用 AlphaTool.Awake() / Start()
      → StartCoroutine(ImportJsonSelectAndRun())
        → 等待 SceneMgr
        → DefLoader.Get().Initialize()
        → 读取 change_card.json → 逐张渲染
```

## spec

见 `specs/tools/injected/spec.md`。

## 启动参数

游戏用以下参数启动才能正确加载 AlphaTool：

```
Hearthstone.exe -offline -launch -autoexport -export-delay 2
```

| 参数 | 必填 | 作用 |
|------|------|------|
| `-offline` | **是** | 触发 AlphaToolLoader.Init() 加载 AlphaToolRuntime.dll；缺失则 DLL 根本不加载 |
| `-launch` | **是** | 触发游戏正式启动；缺失则游戏直接退出，不进入主流程 |
| `-autoexport` | **是** | 触发 AlphaTool.Start() 自动加载 `change_card.json` 渲染，完成后 `Application.Quit()` |
| `-export-delay N` | 否 | 初始化等待秒数（默认 2），给 SceneMgr 足够的就绪时间 |

**常见错误**：漏掉 `-offline`（DLL 不加载，无任何 [inject] 日志）、漏掉 `-launch`（游戏闪退）。

## 冒烟测试

**每次修改 injected/ 代码后必须跑冒烟测试**，验证编译通过 + 游戏正常渲染 + 无异常日志。

### 一键脚本

```bash
# 从项目根目录：
tools\src\injected\smoke_test.cmd
# 或
uv run python tools\src\injected\smoke_test.py
```

脚本自动完成：编译 DLL → 部署 → 清理旧产物 → 启动游戏等待退出 → 检查 WebP/Player.log/.batch_start → 生成 HTML 审查页 → 打开浏览器。

### 测试覆盖

| 卡牌 | 模式 | 验证目标 |
|------|------|---------|
| BG31_361 Bellowing Tyrant | NORMAL, BGS | BG 酒馆随从（tech>0）基础 + 酒馆样式 |
| BG20_HERO_242 Guff Runetotem | NORMAL, BGS, HERO, BGS+HERO | BG 酒馆英雄四种模式组合 |
| HERO_02at_Nerzhul_hl | HERO | 崩溃幸存者（之前 Unity 0x80000003） |
| HERO_04ay | HERO | 崩溃幸存者 |
| HERO_11aj | HERO | 崩溃幸存者（损坏的 CAB 文件） |
| PVPDR_Hero_Kulzon 施法大师库尔佐 | NORMAL, HERO | Asset resolver 失败 — Duels 退役英雄 |
| CORE_CS2_073 冷血 | NORMAL | Asset resolver 失败 — Core Set alias 映射缺失 |
| CORE_EX1_316 力量的代价 | NORMAL | Asset resolver 失败 — Core Set alias 映射缺失 |
| CORE_VAN_EX1_563 玛里苟斯 | NORMAL | Asset resolver 失败 — Core Set alias 映射缺失 |

### 产物

每次跑出独立时间戳目录，历史不覆盖：
`D:\game\Hearthstone\export\smoke_test_YYYYMMDD_HHMMSS\`

### 判定

- 所有 WebP 合法生成 → PASS
- 缺失 WebP / Player.log 含 inject exception / `.batch_start` 残留 → FAIL
- HTML 自动打开，检查后没问题继续，有问题喊停
