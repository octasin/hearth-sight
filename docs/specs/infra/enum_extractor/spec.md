# enum_extractor — DLL 枚举提取封装

封装 `enum_extractor.exe` 子进程调用：定位工具和 DLL、执行、解析 JSON、哨兵错误处理。供 asset 管道直接获取 `{value: enum_name}` 字典，不再各自处理 subprocess / DLL 路径 / JSON 解析。

## 前置依赖

- `infra/paths/` — 定位 `Assembly-CSharp.dll`
- `tools/bin/enum_extractor/enum_extractor.exe` — C# 枚举提取工具，用法见 `tools/enum_extractor/AGENTS.md`

## API

```python
enum_extractor.extract(enum_type: str) -> dict[int, str] | ErrorTuple
enum_extractor.is_error(value) -> bool
enum_extractor.error_message(value) -> str
```

`is_error` / `error_message` 继承自 `InfraModule`（`infra/base/`）。

### `enum_extractor.extract(enum_type)`

| 参数 | 说明 |
|------|------|
| `enum_type` | 枚举类型名，用 `.` 分隔。支持嵌套类型（如 `"RewardItem.UnlockableGameMode"`）和命名空间限定（如 `"Assets.Card.CardTextBuilderType"`）。两级解析：先简单名搜索，失败则尝试命名空间切分 |

内部：
1. 调用 `paths.game()` → `is_error` → 转成自己的哨兵 bubble up
2. 构造 DLL 路径：`<install_path>/Hearthstone_Data/Managed/Assembly-CSharp.dll`，不存在 → error tuple
3. 定位 `tools/bin/enum_extractor/enum_extractor.exe`（通过 `paths.root()`），不存在 → error tuple
4. `subprocess.run([exe, dll_path, enum_type], capture_output=True, text=True)`
5. 退出码 ≠ 0 → error tuple（stderr 内容）
6. `json.loads(stdout)` → key 转 int → `{int(k): v for k, v in parsed.items()}`
7. JSON 解析失败 → error tuple

```python
from src.infra.enum_extractor import enum_extractor

tags = enum_extractor.extract("GAME_TAG")
if enum_extractor.is_error(tags):
    tracker.fatal(enum_extractor.error_message(tags))
```

## 错误处理

模块不判级、不打 log——所有失败统一返回 error tuple，由调用方决定处理方式。

| 场景 | 行为 |
|------|------|
| `paths.game()` 失败 | 通过 `_bubble()` 转成自己的哨兵后 bubble up |
| DLL 不存在 | error tuple |
| exe 不存在 | error tuple |
| 子进程退出码 ≠ 0 | error tuple（stderr 内容） |
| JSON 解析失败 | error tuple |

## 消费者

| 模块 | 用途 |
|------|------|
| `pipeline/tag_registry/` | Step 3：GAME_TAG → tag 骨架；Step 4：8 个 metadata key 枚举 |
| `pipeline/set_registry/` | Step 5：TAG_CARD_SET 枚举 |
