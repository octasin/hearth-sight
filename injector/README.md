# injector — 炉石传说 DLL 自动注入工具

把 AlphaTool / SnapshotCamera / 离线模式注入到 `Assembly-CSharp.dll`，每次游戏更新后一键完成，替代手动 dnSpy 操作。

## 原理

不编译源码，直接从**参考 DLL**（手工 dnSpy 改好的旧版）把类型和方法的 IL 克隆到**目标 DLL**（新版未修改的原版），自动重映射类型引用以适配新版本。

```
参考 DLL (修改后.dll) ──→ injector ──→ patched.dll ──→ ilspycmd 验证
                              ↑
目标 DLL (原版新版本) ────────┘
```

### 参考 DLL 是什么

参考 DLL 就是一个**已经成功注入过的 `Assembly-CSharp.dll`**——不管是手工 dnSpy 改的，还是上一次用 injector 生成的。它是注入内容的唯一来源，里面包含完整的 AlphaTool、SnapshotCamera、离线模式分支等 IL 代码。

### 为什么旧版参考 DLL 能用于新版目标 DLL

注入内容引用的不是"某个特定版本的 DLL"，而是**炉石自身的类型**——`EntityDef`、`SceneMgr`、`Dbf` 等等。injector 的核心操作是 **类型引用重映射**：

```
参考 DLL 里的 EntityDef  ──ImportReference──→  新版 DLL 里的 EntityDef
参考 DLL 里的 SceneMgr   ──ImportReference──→  新版 DLL 里的 SceneMgr
参考 DLL 里的 Dbf<T>     ──ImportReference──→  新版 DLL 里的 Dbf<T>
```

`Mono.Cecil` 的 `ImportReference()` 会把每一个类型引用、方法引用、字段引用都**重定向到目标模块**。所以克隆出来的 IL 自动适配新版游戏的类型系统，不需要重新编译。

### 跨版本的边界

以下情况可以自动适配：
- 类型、字段、属性只是增加或减少
- 方法内部实现变化（我们用参考版本覆盖）
- 类名和命名空间不变

以下情况会导致运行时错误，需要重新手工制作参考 DLL：
- 暴雪**改名**了某个关键类（如 `EntityDef` 变成 `EntityDefinition`）
- 关键方法**签名变更**（参数数量或类型变了）
- 关键类型被**删除**或**合并**到其他类

出现这种情况时，`Player.log` 里会有 `TypeLoadException` 或 `MissingMethodException`，需要用 dnSpy 重新手工注入一次，产出一个新的参考 DLL。

## 环境要求

- [.NET SDK 10.0](https://dotnet.microsoft.com/download)（构建和运行 injector）
- [Python 3.13+](https://www.python.org/) + [uv](https://docs.astral.sh/uv/)（验证用）
- ilspycmd（验证用，装 ILSpy 后自带，或者 `dotnet tool install -g ilspycmd`）

## 文件准备

你需要两个文件：

| 文件 | 说明 | 从哪里来 |
|------|------|----------|
| 参考 DLL | 手工改好的旧版 `Assembly-CSharp.dll` | 之前用 dnSpy 改过的版本 |
| 目标 DLL | 新版未修改的 `Assembly-CSharp.dll` | 战网修复后的游戏目录 |

目标 DLL 路径：`D:\game\Hearthstone\Hearthstone_Data\Managed\Assembly-CSharp.dll`

## 使用方法

### 1. 注入

```bash
cd src/injector
dotnet run --project injector.csproj -- \
  "<目标DLL路径>" \
  "<参考DLL路径>" \
  "<输出DLL路径>"
```

示例：

```bash
dotnet run --project injector.csproj -- \
  "D:/game/Hearthstone/Hearthstone_Data/Managed/Assembly-CSharp.original.dll" \
  "D:/references/Assembly-CSharp修改后.dll" \
  "D:/game/Hearthstone/Hearthstone_Data/Managed/Assembly-CSharp.dll"
```

正常输出：

```
[1/5] Loading assemblies...
[2/5] Cloning new types...
  [add] SnapshotCamera (methods=23, fields=6, nested=1)
  [add] AlphaTool (methods=116, fields=46, nested=42)
[3/5] Replacing modified methods...
  [add-method] Hearthstone.HearthstoneApplication.Job_StartOfflineMode
  [add-nested] Hearthstone.HearthstoneApplication/<Job_StartOfflineMode>d__0
  [replace] Hearthstone.HearthstoneApplication.QueueStartupJobs (259 insns)
[4/5] Patching AntiCheat URL...
  [patch] AntiCheat URL (1 occurrences)
[5/5] Cleaning references & writing...
SUCCESS: Patched assembly written to ...
```

### 2. 验证

```bash
python verify.py "<注入后的DLL路径>"
```

四项检查全部 PASS 才算通过：

```
✅ AlphaTool class present
✅ SnapshotCamera class present
✅ HearthstoneApplication -offline branch
✅ AntiCheat URL patched
```

### 3. 部署

把注入后的 DLL 复制到游戏目录覆盖原文件。建议先备份原文件：

```bash
cp "D:/game/Hearthstone/Hearthstone_Data/Managed/Assembly-CSharp.dll" \
   "D:/game/Hearthstone/Hearthstone_Data/Managed/Assembly-CSharp.dll.bak"
cp patched.dll \
   "D:/game/Hearthstone/Hearthstone_Data/Managed/Assembly-CSharp.dll"
```

### 4. 启动游戏

启动游戏时会自动进入离线模式，出现控制台窗口和"离线模式，强制取消登录"提示，即表示成功。

## 版本更新后怎么做

每次炉石更新后：

1. 用战网修复游戏，获得干净的新版 DLL
2. 备份这个干净 DLL（下次它就是"目标 DLL"）
3. 用上次注入成功的 DLL 作为"参考 DLL"
4. 重新执行注入 → 验证 → 部署

## 日志诊断

如果注入后游戏不显示离线模式，可以查看 Unity 日志定位问题：

```
%AppData%\..\LocalLow\Blizzard Entertainment\Hearthstone\Player.log
```

搜索 `NullReferenceException`、`TypeLoadException`、`MissingMethodException` 等异常信息定位问题。

## 常见问题

**Q: 注入成功但游戏里没效果？**
A: 检查 `Player.log` 里有没有 `TypeLoadException` 或 `MissingMethodException`。如果有，说明游戏版本变化较大，目标 DLL 和参考 DLL 的类型定义不兼容，需要重新用 dnSpy 手工改一次作为新参考。

**Q: ilspycmd 找不到？**
A: `dotnet tool install -g ilspycmd` 或下载 [ILSpy](https://github.com/icsharpcode/ILSpy)。

**Q: 输出 DLL 比参考 DLL 大？**
A: 正常。IL 克隆会产生略大的元数据（类型引用重映射），不影响功能。
