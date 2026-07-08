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

`tools/src/AlphaToolRuntime/Bootstrap.cs` — AlphaToolLoader 的 C# 参考源码（注入器用直接 IL 生成等价代码，不编译此文件）。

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

```bash
# 1. 编译 + 部署
cd tools/src/AlphaToolRuntime && rm -rf bin obj && dotnet build -c Release && \
  cp bin/Release/netstandard2.0/AlphaToolRuntime.dll <游戏根目录>/

# 2. 准备测试数据（<游戏根目录>/change_card.json）
#    不加修改直接渲染用 "noChange": true
#    修改 tag/文本后渲染不加 noChange，在 entry 里提供 tags/name/text 字段

# 3. 启动
cd <游戏根目录>
Hearthstone.exe -offline -launch -autoexport -export-delay 2

# 4. 检查
ls export/<folder>/*.png           # 渲染产物
grep "\[inject\]" Player.log       # 排查用（路径见下）

# 5. Player.log 路径
# %USERPROFILE%\AppData\LocalLow\Blizzard Entertainment\Hearthstone\Player.log
```
