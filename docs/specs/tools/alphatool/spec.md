# injected — DLL 注入载荷

人手编写的 C# 源码，编译为 `AlphaToolRuntime.dll`，由 Bootstrap（injector 注入到游戏 DLL 的 AlphaToolLoader）在运行时通过 `Assembly.Load` 加载。

源码位置：`tools/alphatool/`。编译入口：`tools/AlphaToolRuntime/AlphaToolRuntime.csproj`（编译目标为游戏 mscorlib）。

## 注入内容总览

| 模块 | 方式 | 说明 |
|------|------|------|
| AlphaTool | 独立 DLL，运行时 Assembly.Load | 批量渲染主控 MonoBehaviour（partial class，11 文件） |
| SnapshotCamera | 同上 | 截图工具 |

不再通过 IL 克隆注入 HearthstoneApplication 补丁或 BaseUI 补丁。离线模式由 AlphaTool 自身处理（等待 SceneMgr 就绪后 init DefLoader）。

---

# AlphaTool

批量渲染主控 MonoBehaviour。行为规范见 `specs/pipeline/card_image/tools/alphatool.md`——包含 `change_card.json` 格式、渲染流程、checkpoint 机制、诊断日志、黑名单、启动参数等完整描述。本文件只记录源码特有的实现细节（生命周期管理、控制台、自定义卡框）和编译/部署相关信息。

## 入口与生命周期

AlphaTool 是 MonoBehaviour 单例：

- **Awake**：检测重复实例并 Destroy、分配控制台窗口（`AllocConsole`）
- **OnDestroy**：释放资源（RenderTexture、custom frames 纹理、协程）
- **`Get()`**：懒工厂，提供全局单例访问

### config.json — 运行时连接配置（游戏根目录）

AlphaTool 启动时读**游戏根目录**（`Application.dataPath/..`）的 `config.json`，取
`baseUrl` 与 `token` 两字段（缺任一或缺文件则静默 `m_isConfigReady = false`，渲染
请求全部跳过）。该文件连接本仓 FastAPI 服务（X-API-Key 即 token）——**仓库无写入
方**，属游戏安装侧的手工配置，不入 git；管线/测试都不感知它。

控制台分配后通过 `SetConsoleMode` 关闭 `ENABLE_QUICK_EDIT_MODE`（需同时置 `ENABLE_EXTENDED_FLAGS`），防止鼠标点击触发标记模式阻塞输出。

### Start()

Unity 生命周期入口。检测 `-autoexport` → 启动 `ImportJsonSelectAndRun()` 协程。`-export-delay N` 调整初始化等待秒数（默认 2，支持浮点）。

### ImportJsonSelectAndRun()

整体流程见 `alphatool.md`。源码特有细节：

- 轮询 `SceneMgr.Get()`（捕获异常继续轮询，60s 超时降级继续）
- `DefLoader.Get().Initialize()` 失败则 `Application.Quit()`——离线模式下 DefLoader 初始化是硬依赖
- 逐卡包裹在 try-catch 中，异常记日志后继续；CreateActor 和 TakeObjectSnapshot 调用也各自有 try-catch 保护

### 自定义卡框

`ApplyCustomFrame(Actor)` 按 class 替换卡牌材质贴图。素材从 `<游戏根目录>/Custom/Frames/<classId>.png|.jpg` 加载。通过 `sharedMaterials` 修改贴图（非 `GetMaterial()`），避免批量模式下的 Material 实例泄漏。加载失败静默降级。

## 诊断日志补充

核心渲染管线的 15 个追踪点见 `alphatool.md`。此外以下错误降级路径也有对应 `[inject]` 日志：

- DefLoader 初始化失败
- 反射字段缺失
- LayerMask 无效
- API 超时
- checkpoint 清理失败
- CreateActor / TakeObjectSnapshot 异常

## 游戏版本兼容 — CreateActor 的反射适配

不同游戏版本的 `DefLoader.GetCardDef` 签名不同：

| 版本 | 签名 |
|------|------|
| Event 1 (旧版) | `DisposableCardDef GetCardDef(string cardId)` |
| 主游戏 (新版) | `DisposableCardDef GetCardDef(string cardId, TAG_PREMIUM premium)` |

为让同一份 `AlphaToolRuntime.dll` 兼容两个版本，`CreateActor` 不再直接调用 `GetCardDef`，改为通过 `_GetCardDef` 辅助方法在运行时反射匹配：

1. 用 `Type.GetMethod("GetCardDef", new Type[] { typeof(string), typeof(TAG_PREMIUM) })` 查找双参版本
2. 找到 → 传 `(cardId, premiumType)` 调用
3. 找不到 → 用 `Type.GetMethod("GetCardDef", new Type[] { typeof(string) })` 回退到单参版本，premium 后续通过 Actor 的 `SetPremium()` 单独设置

反射调用仅在 `CreateActor` 初始化阶段执行（每卡一次），不影响批量渲染性能。两个版本编译均 0 error，运行时匹配到各自正确的重载。

---

# SnapshotCamera

截图工具 MonoBehaviour。核心方法：

- `TakeObjectSnapshot(GameObject, width, height)` → `byte[]`：对指定 GameObject 渲染截图，返回 PNG 字节

---

# 启动验证

注入完成后、正式渲染前，进行一次冒烟测试验证注入有效。

## 流程

1. 选一张基础卡（如 `CS2_124`），构造单条 `change_card.json`
2. 启动游戏（`-offline -launch -autoexport -export-delay 2`），等待退出
3. 检查预期 PNG 是否产出

## WebP 编码（2026-07-10 起）

渲染输出直接在 C# 侧编码 WebP——`SnapshotCamera.cs` 经 P/Invoke 调
`libwebp.dll`（`WebPEncodeLosslessRGBA`，无损 RGBA），`DllNotFoundException`
时降级 PNG fallback；Python 侧转换层（PNG→WebP 后处理）已整体移除，
消除中间 PNG 落盘环节。

## 结果处理

| 结果 | 诊断 | 处理 |
|------|------|------|
| PNG 存在 | — | 验证通过，继续正常流程 |
| PNG 不存在 + 进程异常退出 | 检查 Player.log 中 `[inject]` 日志 | fatal — 给出最后一条诊断日志 |
| PNG 不存在 + 进程正常退出 (rc=0) | 无 `[inject]` 日志 → 入口方法未执行；有日志 → 按最后一条日志定位 | fatal — AlphaTool 加载失败 |
