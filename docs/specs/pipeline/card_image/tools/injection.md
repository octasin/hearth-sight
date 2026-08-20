# card_image — DLL 注入与渲染（C# 层）

将 AlphaTool C# 模块注入游戏 DLL，启动炉石客户端批量渲染卡牌图片。Python 数据管道生成 `change_card.json` 后，由本工具负责实际的渲染执行。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `Assembly-CSharp.dll` | `<install_path>/Hearthstone_Data/Managed/` | 游戏原生 DLL |
| `AlphaToolRuntime.dll` | `tools/AlphaToolRuntime/` 编译产出 | Bootstrap 运行时加载 |
| `injector.exe` | `tools/bin/injector/injector.exe` | DLL 注入工具 |
| `change_card.json` | Python 管道产出 → 游戏根目录 | 待导出卡牌列表 |
| product.db | `infra/product_db/` | 游戏 exe 路径 |

## 输出

| 输出项 | 说明 |
|--------|------|
| PNG 卡图 | `<游戏根目录>/export/<folder>/<outName>.png` |
| DLL 覆盖 | 游戏目录 `Assembly-CSharp.dll` → 注入后版本 |
| `render_blacklist.toml` | 确认崩溃卡列表（`artifacts/card_images/`） |

## 架构

Bootstrap + Plugin：injector 用 Cecil 向游戏 DLL 注入 ~60 条 IL 的 `AlphaToolLoader` 类 → 游戏启动时 `Assembly.Load` 加载独立编译的 `AlphaToolRuntime.dll`。

详见 `specs/tools/injector/spec.md` 和 `specs/tools/injected/spec.md`。

## 处理流程

### 1. AlphaToolRuntime.dll 部署

编译产出 `AlphaToolRuntime.dll` 复制到游戏根目录。Bootstrap 的 `Init()` 在运行时用 `Assembly.Load(byte[])` 加载。

### 2. 注入状态检测

检测游戏目录 DLL 是否已包含 AlphaTool：

```python
data = open(dll_path, 'rb').read()
is_injected = b'A\x00l\x00p\x00h\x00a\x00T\x00o\x00o\x00l\x00' in data
```

原始 DLL（来自暴雪）不含此字符串。注入后的 DLL 含 Bootstrap 注入的 `AlphaToolLoader` 类名。二进制扫描 22MB，毫秒级。

- **已注入** → 跳过注入
- **未注入** → 继续步骤 3

### 3. 注入

`injector.exe <游戏DLL>` 修改游戏 DLL：
- 注入 AlphaToolLoader Bootstrap 类（直接 IL 生成）
- 在 `HearthstoneApplication.Awake()` 开头插入 `call AlphaToolLoader.Init()`
- 替换 AntiCheat URL

不再需要 `artifacts/reference.dll`。

### 4. 启动游戏

```
<游戏exe> -offline -launch -autoexport -export-delay 2
```

游戏加载 → AlphaToolLoader.Init() 检测 `-offline` → Assembly.Load(AlphaToolRuntime.dll) → AddComponent → AlphaTool.Start() → ImportJsonSelectAndRun() 协程：
1. 等待 SceneMgr 就绪
2. `DefLoader.Get().Initialize()`
3. 读取 `change_card.json`
4. 渲染每张卡图
5. `Application.Quit()`

支持分 batch：若卡片太多，拆成多批，每批间重启游戏。由 Python 层负责拆分 `change_card.json`。

### 5. 崩溃恢复与二分排查

部分卡牌的 asset bundle 损坏会导致 Unity 原生层崩溃（进程直接死亡，C# try-catch 无法捕获）。

检测：启动游戏 → 等待超时 → 进程已死且最后一张未渲染 → 记录嫌疑人。

二分排查：
1. 将该 batch 一分为二，分别启动游戏渲染
2. 哪半 crash → 继续二分
3. 直到定位单张卡 → 确认凶手
4. 写入 `render_blacklist.toml`

下次管道运行跳过黑名单中的卡。

### 6. 黑名单

`artifacts/card_images/render_blacklist.toml`：

```toml
version = 1

[[entries]]
cardID = "HERO_11aj"
dbf_id = 119727
status = "confirmed"
reason = "native_crash"
discovered_version = "«version_name»"
discovered_at = "«ISO timestamp»"
```

- `status`：`confirmed`（二分确认）/ `suspected`（存疑，下次管道重新二分验证）
- 跨版本持久化——黑名单不被版本更新清空

### 7. 完成

渲染全部完成（跳过黑名单卡）→ 返回 PNG 数量给 Python 管道。

## 日志

C# 侧无独立日志文件——渲染循环的输出由游戏 `Player.log` 承载，异常时由 Python 管道取证至 `logs/card_image/v<version_name>/<run_id>/`。

## 与其他资产的关系

| 上游 | 使用方式 |
|------|---------|
| `infra/product_db/` | 定位游戏 exe |
| Python 管道 | 提供 `change_card.json` |
