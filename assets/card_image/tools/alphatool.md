# AlphaTool C# 模块

炉石客户端内部注入的 C# 渲染模块。游戏启动后读取 `change_card.json`，逐张调用 Unity CardRenderer 导出卡牌 PNG，全部完成后自动退出。

> 本文件描述 C# 模块的**内部行为**。DLL 注入流程、游戏启动、崩溃恢复的 Python 侧逻辑见 `injection.md`。

## 注入位置

AlphaTool 通过 IL 注入修改 `Assembly-CSharp.dll`，涉及两个类：

### HearthstoneApplication — 离线模式启动

在 `HearthstoneApplication` 中注入 `Job_StartOfflineMode()`，当启动参数含 `-offline` 时触发：

```csharp
if (HearthstoneApplication.CommandLineArgs.Contains("-offline"))
{
    Processor.QueueJob("HearthstoneApplication.StartOfflineMode", this.Job_StartOfflineMode(), ...);
    return;
}
```

`Job_StartOfflineMode()` 等待 `SceneMgr` 就绪后调用 `DefLoader.Get().Initialize()`，设置 `AlphaTool.Get().m_offlineMode = true`。

此时 AlphaTool 类已随 DLL 注入存在，`m_offlineMode` 标记让后续渲染逻辑跳过需要在线服务的检查。

### AlphaTool — 渲染工具本体

`AlphaTool` 是一个 `MonoBehaviour`，挂载到游戏启动时的某个 GameObject 上。核心入口：

| 方法 | 角色 |
|------|------|
| `Start()` | Unity 生命周期入口，检测 `-autoexport` 并触发自动渲染 |
| `ImportJsonSelectAndRun()` | 协程，读取 JSON → 逐张处理 → 退出 |
| `RenderAndSave(cardID, ...)` | 启动渲染协程（fire-and-forget） |
| `RenderAndSaveImpl(cardID, ...)` | 实际渲染协程：CreateActor → 截图 → 保存 PNG |
| `RenderDynamicAndSaveImpl(...)` | 动态卡图渲染（GIF/APNG 逐帧导出） |
| `CreateActor(cardID, ...)` | 创建 Unity Actor GameObject |
| `BuildCardJson(cardID)` | 构建单卡数据字典（用于 API 提交，非渲染） |

## 启动参数

正确组合：

```
Hearthstone.exe -offline -launch -autoexport
```

三个参数各司其职：

| 参数 | 作用 |
|------|------|
| `-launch` | 触发游戏正式启动（缺失则直接退出，不进入主流程） |
| `-offline` | 走离线模式，跳过登录和 Battle.net 连接 |
| `-autoexport` | 自动加载 `change_card.json` 并渲染，完成后自动退出 |
| `-export-delay N` | （可选）初始化等待秒数，默认 2，支持浮点 |

## change_card.json

### 文件位置

`Application.dataPath/../change_card.json`（即游戏根目录）。

### 自动加载规则

`ImportJsonSelectAndRun()` 先检查游戏根目录的 `change_card.json`：

| 文件存在 | `-autoexport` | 行为 |
|---------|---------------|------|
| 是 | — | 直接加载，不弹对话框 |
| 否 | 是 | 输出日志后 `Application.Quit()`，不弹框 |
| 否 | 否 | 弹出 Windows 文件选择对话框 |

### 结构

**新版（数组）**：JSON 数组，每项一个独立渲染任务。

```json
[
  {"cardID": "EX1_350", "premium": "NORMAL", "width": 512, "height": 707},
  {"cardID": "CS2_124", "useBattlegroundsStyle": true, "folder": "export/bgs"}
]
```

**旧版（字典）**：`{"<cardID>": {参数}}`。导入时自动兼容转换（取 `dict.Values` 转为 list），但同 cardID 只保留一条，多次渲染同一张卡的不同模式会静默丢失。**新代码应始终使用数组格式。**

### 字段

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `cardID` | string | —（必填） | 卡牌 ID，如 `"EX1_350"` |
| `premium` | enum | `NORMAL` | 卡面品质：`NORMAL` / `GOLDEN` / `DIAMOND` / `SIGNATURE` |
| `width` | int | `512` | 导出图片宽度（像素） |
| `height` | int | `707` | 导出图片高度（像素） |
| `useBattlegroundsStyle` | bool | `false` | 使用战棋卡框 |
| `useHeroStyle` | bool | `false` | 使用英雄卡框（HERO 卡应始终设为 `true`） |
| `dynamic` | bool | `false` | 导出动态 GIF/APNG（逐帧渲染） |
| `waitTime` | float | `0.1` | 截图前等待秒数（让动画播完） |
| `outName` | string | 同 cardID | 输出文件名（不含扩展名），最终文件为 `{outName}.png` |
| `folder` | string | `Snapshots/` | 输出子目录。相对于游戏根目录（`Application.dataPath/../`） |
| `noChange` | bool | `false` | 跳过数据修改，直接按 EntityDef 现有数据渲染 |
| `export` | bool | `true` | 是否执行实际导出。`false` 时只修改数据不截图 |
| `cardName` | string | — | 覆盖卡牌名称（仅 `noChange=false` 时生效） |
| `cardText` | string | — | 覆盖卡牌描述文本（仅 `noChange=false` 时生效） |
| `text_builder_type` | int | — | 覆盖 `OVERRIDECARDTEXTBUILDER` tag + 清除 text builder 缓存（仅 `noChange=false` 时生效） |
| `tags` | dict | — | `{tagId: tagValue}`，覆盖/添加游戏 tag（仅 `noChange=false` 时生效）。key 为数字字符串如 `"45"`，value 为 int |

### `text_builder_type` 字段

`EntityDef.GetCardTextBuilder()` 内部将 builder 缓存在 `m_cardTextBuilder`。只设 tag 782（`OVERRIDECARDTEXTBUILDER`）不生效——因为缓存在之前的调用中已经写入。

处理逻辑：

```csharp
if (entry.ContainsKey("text_builder_type"))
{
    int builderType = Convert.ToInt32(entry["text_builder_type"]);
    entityDef.SetTag(GAME_TAG.OVERRIDECARDTEXTBUILDER, builderType);
    entityDef.ClearCardTextBuilder();
    changed = true;
}
```

必须同时调 `ClearCardTextBuilder()` 清除缓存，下一次 `GetCardTextBuilder()` 才会重新检查 tag 782。

典型用途：设 `text_builder_type: 0`（DEFAULT builder），让 Python 管道已渲染好的 `cardText` 直出，不被游戏 builder 二次处理。需要覆盖的 builder type：4、5、14、15、20、23、30、37、38（这些裸调 `string.Format` 或对命名花括号不安全）。

## 渲染流程

### 完整生命周期

```
Start()
  ├── 检测 -autoexport → 启动协程 ImportJsonSelectAndRun()
  │
  └── ImportJsonSelectAndRun()
        ├── 等待 export-delay 秒（默认 2s）
        ├── DefLoader.Get().HasLoadedEntityDefs() 检查
        ├── 读 render_blacklist.txt → 构建黑名单 HashSet
        ├── 读 change_card.json → 解析为 List<object>
        ├── 写 .batch_start checkpoint
        │
        └── foreach entry:
              ├── 解析字段（cardID / premium / noChange 等）
              ├── 检查黑名单 → 命中则 skip
              ├── noChange=true 分支：
              │     └── 写 checkpoint → RenderAndSave() → 删 checkpoint
              │
              ├── noChange=false 分支：
              │     ├── DefLoader.Get().GetEntityDef(cardID) → null 则 skip
              │     ├── GameDbf.GetCardRecord(dbId) → null 则 skip
              │     ├── 应用 cardName / cardText / text_builder_type / tags
              │     └── 写 checkpoint → RenderAndSave() → 删 checkpoint
              │
              ├── yield return new WaitForSecondsRealtime(waitTime)
              └── num++

        完成后 → Application.Quit()
```

### 渲染细节（RenderAndSaveImpl）

```
RenderAndSaveImpl(cardID, premium, width, height, bgs, isHero, waitTime, folder, outName)
  ├── CreateActor(cardID, premium, bgs, isHero)
  │     ├── DefLoader.Get().GetEntityDef(cardID) → null 则 return null
  │     ├── 根据 premium 选择 CollectionManager.Get().GetCardTextureSource()
  │     └── AssetLoader.Get().InstantiatePrefab(cardDef) → 实例化 Actor GameObject
  │
  ├── Actor.transform 设置（position/rotation/scale）
  ├── yield return new WaitForSecondsRealtime(waitTime)
  ├── TakeObjectSnapshot(actor, width, height) → 截图
  ├── File.WriteAllBytes(path, snapshotBytes) → 保存 PNG
  └── UnityEngine.Object.Destroy(actor)
```

### 动态渲染（RenderDynamicAndSaveImpl）

`dynamic=true` 时走此路径。逐帧渲染并合成为 GIF/APNG。流程与静态渲染类似，但循环多次截图并合成动画文件。

## autoexport 参数行为

`-autoexport` 改变 AlphaTool 的三处行为：

| 位置 | 无 autoexport | 有 autoexport |
|------|-------------|--------------|
| `Start()` | 不自动调用 `ImportJsonSelectAndRun()` | 自动启动渲染协程 |
| JSON 文件不存在 | 弹出文件选择对话框 | 日志输出后 `Application.Quit()` |
| 渲染完成 | 停在游戏内，不退出 | `Application.Quit()` 自动退出 |

`Application.Quit()` 仅在 standalone build 生效（Unity Editor 中无效），管道使用 build 版游戏。

## waitTime 与批处理

### 逐卡等待

每张卡渲染后 `yield return new WaitForSecondsRealtime(waitTime)`，默认 0.1 秒。`WaitForSecondsRealtime` 不受 `Time.timeScale` 影响。

Python 管道将**最后一条**的 `waitTime` 设为 5 秒，确保最后一张卡渲染完成后再触发 `Application.Quit()`。

### export-delay 初始化等待

`ImportJsonSelectAndRun()` 入口 `yield return new WaitForSecondsRealtime(exportDelay)`，默认 2 秒。通过 `-export-delay N` 调整。目的是等待游戏异步初始化完成（SceneMgr、DefLoader 等）。

为何是固定秒数而非检查 `ServiceManager`：`ServiceManager` 定义在 `Assembly-CSharp.dll` 以外的依赖 DLL 中。注入到 `AlphaTool` 类时 dnSpy 编译找不到该类型（CS103）。`CreateActor` 内部已有 `DefLoader.HasLoadedEntityDefs()` 保护，这里的等待和 DefLoader 检查是兜底。

### 分 batch

若 `change_card.json` 条目总数 > 1000，Python 层拆分为多批，每批间重启游戏。AlphaTool 本身不感知 batch 概念——每次启动处理当时 `change_card.json` 中的全部条目。

## 逐卡异常保护

`ImportJsonSelectAndRun()` 的 foreach 循环内，每张卡的处理逻辑包裹在 try-catch 中：

```csharp
try
{
    // 逐卡处理：entityDef → cardRec → tags → RenderAndSave
}
catch (Exception ex)
{
    UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun - EXCEPTION for cardID=" + cardId + ": " + ex.Message);
}
```

异常时记日志（含 cardID + 异常消息），`num++` 照常执行，循环继续。防止一张卡抛 C# 异常导致协程终止、后续全部跳过、`Application.Quit()` 也不执行。

**注意**：此 try-catch 只能捕获 C# 层异常。Unity 原生层崩溃（如 asset bundle 损坏的 `CAB-xxx is corrupted!`）会导致进程直接死亡，try-catch 无效。原生崩溃由 checkpoint 机制处理。

## Checkpoint 机制

部分卡牌的 asset bundle 损坏会触发 Unity 原生层崩溃，进程直接死亡。Checkpoint 机制用于 Python 侧事后检测肇事卡。

### 文件清单

| 文件 | 路径 | 内容 | 生命周期 |
|------|------|------|---------|
| per-card checkpoint | `export/checkpoints/{outName}` | cardID（GUID 字符串） | 渲染前创建，成功后删除 |
| batch 启动标记 | `export/checkpoints/.batch_start` | JSON 条目总数 | 批次开始时创建，不删除 |

### 写入时机

**`.batch_start`**：JSON 解析完成后、foreach 进入前写入。内容为 `jsonList.Count.ToString()`。Python 侧用于区分"启动即崩"（`.batch_start` 不存在）和"某张卡崩了"（`.batch_start` 存在）。

**per-card checkpoint**：在 `RenderAndSave()` 调用前写入，在 `RenderAndSave()` 调用后（try-catch 内部）删除。路径为 `export/checkpoints/{outName}`（outName 即 `dbf_id` 或 `{dbf_id}_bgs`），内容为 cardID。

### 崩溃检测逻辑

- **正常完成**：checkpoint 创建后被删除，不留痕迹
- **C# 异常**：try-catch 捕获，checkpoint 被删除（`File.Delete` 在 catch 之前），不留痕迹——避免将静默失败误判为崩溃
- **原生崩溃**：进程死亡，checkpoint 文件残留 → Python 侧检测到残留 → 列为嫌疑人

### 黑名单

`ImportJsonSelectAndRun()` 在 foreach 循环前读取游戏根目录的 `render_blacklist.txt`：

```
# 注释行
HERO_11aj
CS2_124
```

每行一个 cardID，`#` 开头为注释。HashSet 加载后在 foreach 内跳过命中条目。防御深度——确保 Python 过滤万一漏了也不会传给游戏渲染。

Python 侧维护对应的 `artifacts/card_images/render_blacklist.toml`（结构化格式，含 status/dbf_id/版本等元数据），每批启动前同步 `render_blacklist.txt` 到游戏根目录。

## 诊断日志

所有诊断日志使用 `UnityEngine.Debug.Log("[inject] <message>")` 格式，输出到游戏 `Player.log`。共 15 个追踪点：

| # | 方法 | 条件 | 日志关键词 |
|---|------|------|-----------|
| 1 | `Start()` | 检测到 `-autoexport` | `Start() -autoexport detected` |
| 2 | `ImportJsonSelectAndRun()` | 入口 | `entry, delay=Xs` |
| 3 | `ImportJsonSelectAndRun()` | JSON 解析后 | `loaded JSON, count=N entries` |
| 4 | `ImportJsonSelectAndRun()` | entry 不是 dict | `skipping non-dict entry at index=N` |
| 5 | `ImportJsonSelectAndRun()` | GetEntityDef null | `GetEntityDef returned null for cardID=X` |
| 6 | `ImportJsonSelectAndRun()` | GetCardRecord null | `GetCardRecord returned null for cardID=X` |
| 7 | `ImportJsonSelectAndRun()` | 每卡处理完 | `card X processed, export=Y changed=Z` |
| 8 | `ImportJsonSelectAndRun()` | 全部完成 | `complete, total=N processed=M` |
| 9 | `RenderAndSaveImpl()` | 入口 | `entry, cardID=X premium=Y bgs=Z` |
| 10 | `RenderAndSaveImpl()` | CreateActor null | `CreateActor returned null for cardID=X` |
| 11 | `RenderAndSaveImpl()` | TakeObjectSnapshot null | `TakeObjectSnapshot returned null for cardID=X` |
| 12 | `CreateActor()` | entityDef null | `entityDef is null, CardID=X` |
| 13 | `CreateActor()` | cardDef null | `cardDef is null, CardID=X` |
| 14 | `CreateActor()` | gameObject is null | `gameObject is null, CardID=X` |
| 15 | `RenderDynamicAndSaveImpl()` | CreateActor null | `CreateActor returned null for cardID=X` |

排查时搜索 `Player.log` 中的 `[inject]` 即可定位失败卡在哪个环节。

## 注意事项

- `Array.IndexOf` 不需要 `using System.Linq`，Unity 的 `System` 命名空间自带
- `Application.Quit()` 仅在 standalone build 生效，Editor 中无效
- `change_card.json` 的删除由 Python 侧负责，不在游戏代码中处理（避免崩溃时丢失 JSON 无法排查）
- 同一张卡多次渲染不同模式时，必须用新版数组格式，且通过 `folder` 区分输出路径避免文件名冲突
- HERO 卡（tag 202=3）渲染时应设 `useHeroStyle: true`，否则使用普通随从卡框
