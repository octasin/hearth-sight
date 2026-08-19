# paths — 路径解析

提供游戏安装目录和项目根目录。供其他 infra 模块定位游戏文件和项目内工具。

## API

```python
paths.game() -> Path | ErrorTuple           # 游戏安装目录
paths.root() -> Path                         # 项目根目录（不会失败）
paths.is_error(value) -> bool
paths.error_message(value) -> str
```

`is_error` / `error_message` 继承自 `InfraModule`（`infra/base/`）。

### `paths.game()`

遍历策略列表，返回第一个通过 `Hearthstone.exe` 校验的候选路径。全部失败则返回 error tuple。

```python
from src.infra.paths import paths

game_dir = paths.game()
if paths.is_error(game_dir):
    tracker.fatal(paths.error_message(game_dir))
```

### `paths.root()`

返回项目根目录 `Path`。通过 `Path(__file__).parent.parent.parent` 从本模块位置向上三级推导。不会失败——模块已安装在项目内，路径始终存在。

```python
exe_path = paths.root() / "tools" / "bin" / "enum_extractor.exe"
```

## 验证（game）

每个策略返回的候选路径必须通过校验才算成功：`<candidate>/Hearthstone.exe` 必须存在。路径存在但 exe 不存在（卸载残留、目录被移动）→ 视为该策略失败，尝试下一个。

## 当前策略

从 `infra/product_db/` 读取 `install_path` → 校验 `Hearthstone.exe` 存在 → 通过则返回。

## 可能的退化策略（未来）

以下为预留方向，当前未实现：

- 注册表查询（`HKEY_LOCAL_MACHINE\SOFTWARE\...`）
- 固定路径探测（`C:\Program Files (x86)\Hearthstone`）
- 用户手动配置（`config/` 下配置文件）

退化顺序和具体路径待定。接口不因退化策略变化而改变。

## 消费者

| 模块 | 用途 |
|------|------|
| `infra/strings/` | `paths.game() / "Strings/"` |
| `infra/dbf/` | `paths.game() / "Data/Win/dbf.unity3d"` |
| `infra/enum_extractor/` | `paths.game()` 定位 DLL + `paths.root()` 定位 exe |
| `infra/core_hash/` | `paths.game()` 定位 dbf 和 Strings 计算 core_hash |
| `pipeline/version/` | 调用 `infra/core_hash/` 和 `infra/product_db/`，不直接依赖 paths |
| `pipeline/full_cs/` | `paths.game()` 定位 DLL 供 ilspycmd 反编译 |
| `pipeline/backup/` | `paths.game()` 定位 dbf、Strings、Managed 做备份 |
| `pipeline/card_text/` | `paths.root()` 定位 `artifacts/full_cs/` 下的反编译产出 |
| `pipeline/card_image/` | `paths.game()` 定位 exe 路径，启动渲染 |
