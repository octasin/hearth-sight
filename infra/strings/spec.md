# strings — 游戏文本提取

从炉石安装目录 `Strings/` 读取 TSV 文本文件，返回 `{TAG: TEXT}` 字典。

## 前置依赖

- `infra/paths/` — 定位 `<install_path>/Strings/`

## API

```python
strings.load(locale: str, name: str) -> dict[str, str] | ErrorTuple
strings.is_error(value) -> bool
strings.error_message(value) -> str
```

`is_error` / `error_message` 继承自 `InfraModule`（`infra/base/`）。

返回值要么是 `{TAG: TEXT}` 字典，要么是哨兵错误元组。

### `strings.load(locale, name)`

从 `<install_path>/Strings/<locale>/<name>.txt` 读取 TSV，解析为 `{TAG: TEXT}` 字典。

| 参数 | 说明 |
|------|------|
| `locale` | 语言目录名，如 `"zhCN"` |
| `name` | 文件名（不含 `.txt`），如 `"GLOBAL"`、`"GLUE"` |

```python
from src.infra.strings import strings

global_txt = strings.load("zhCN", "GLOBAL")
if strings.is_error(global_txt):
    tracker.error(strings.error_message(global_txt))
```

## 文件格式

TSV，三列：

```
TAG\tTEXT\tCOMMENT
```

只提取前两列，`COMMENT` 丢弃。`#` 开头的行为注释，跳过不解析。空 key 的行也跳过。

每行的 value 经过两步处理（对应 C# `GameStringTable.LoadEntry`）：
1. `.strip()` — 去除首尾空白
2. `_decode_whitespaces()` — `\n` → 真实换行符，`\t` → 真实 tab（对应 C# `TextUtils.DecodeWhitespaces`）

`csv.reader(delimiter="\t")`，`encoding="utf-8"`。用 `@lru_cache(maxsize=128)` 缓存已加载的 locale/name 组合。

## 错误处理

模块不判级、不打 log——所有失败统一返回 error tuple，由调用方决定处理方式。

| 场景 | 行为 |
|------|------|
| `paths.game()` 失败 | 通过 `_bubble()` 转成自己的哨兵后 bubble up |
| 文件不存在 | error tuple |
| 文件编码错误（`UnicodeDecodeError`） | error tuple |
| 格式错误（单行列数不足） | 跳过该行，继续解析 |

## 消费者

| 模块 | 用途 |
|------|------|
| `pipeline/tag_registry/` | Step 4 元数据中文标签、Step 6 关键字中文描述 |
| `pipeline/set_registry/` | Step 7 GLOBAL.txt 中文名解析、Step 9 GLUE.txt 年份名 |
| `pipeline/card_text/` | renderer 通过 `game_strings.py` → `get_gs()` 加载 GAMEPLAY.txt |
