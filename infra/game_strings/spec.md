# game_strings — GameStrings.cs Map 解析

从 `artifacts/full_cs/GameStrings.cs` 定位 `public static Map<T, string>` 块，提取 `{enum_name: GLOBAL_KEY}` 字典。

## 前置依赖

- `pipeline/full_cs/` — 产出 `artifacts/full_cs/GameStrings.cs`

## API

```python
game_strings.load_map(map_name: str) -> dict[str, str] | ErrorTuple
game_strings.is_error(value) -> bool
game_strings.error_message(value) -> str
```

`is_error` / `error_message` 继承自 `InfraModule`（`infra/base/`）。

返回值要么是 `{enum_name: GLOBAL_KEY}` 字典，要么是哨兵错误元组。key 为枚举值名（不含类型前缀，如 `"BASIC"` 而非 `"TAG_CARD_SET.BASIC"`）。

### `game_strings.load_map(map_name)`

从 `artifacts/full_cs/GameStrings.cs` 定位指定 Map 变量声明，解析每个 `{T.ENUM_NAME, "GLOBAL_KEY"}` 条目，返回 `{ENUM_NAME: GLOBAL_KEY}` 字典。

```python
from src.infra.game_strings import game_strings

csn = game_strings.load_map("s_cardSetNames")
if game_strings.is_error(csn):
    tracker.error(game_strings.error_message(csn))
```

## 文件格式

GameStrings.cs 为 ilspycmd 反编译产物（`pipeline/full_cs/`）。每个 Map 变量结构固定：

```csharp
public static Map<TAG_CARD_SET, string> s_cardSetNames = new Map<TAG_CARD_SET, string>
{
    {
        TAG_CARD_SET.BASIC,
        "GLOBAL_CARD_SET_BASIC"
    },
    {
        TAG_CARD_SET.EXPERT1,
        "GLOBAL_CARD_SET_EXPERT1"
    },
    ...
};
```

### 解析策略

- 按变量名精确定位声明行 → 括号匹配提取最外层 `{...}` 块 → 正则逐条目匹配
- 条目的枚举值部分提取点号后的 `NAME` 部分，丢弃类型前缀。如 `TAG_CARD_SET.BASIC` → `"BASIC"`
- 块解析失败（变量不存在/括号不匹配）→ error tuple
- 不关心的 Map 变量不会受到其他变量的条目污染——每个 `load_map` 调用定位到独立块

## 错误处理

模块不判级、不打 log——所有失败统一返回 error tuple，由调用方决定处理方式。

| 场景 | 行为 |
|------|------|
| `artifacts/full_cs/GameStrings.cs` 不存在 | error tuple |
| 文件编码错误 | error tuple |
| Map 变量未找到 | error tuple |
| 块括号不匹配 | error tuple |

## 消费者

| 模块 | 用途 |
|------|------|
| `pipeline/tag_registry/` | Step 4：8 个元数据 Map（`s_classNames`、`s_raceNames` 等） |
| `pipeline/set_registry/` | Step 6：`s_cardSetNames` |
