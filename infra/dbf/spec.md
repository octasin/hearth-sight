# dbf — dbf.unity3d asset 提取

从 `dbf.unity3d` 中按名称提取 dbf asset，返回解析后的数据。供各管道使用，封装 UnityPy 加载和 container 查找的重复逻辑。

## 前置依赖

- `infra/paths/` — 定位 `<install_path>/Data/Win/dbf.unity3d`
- UnityPy — 解包 Unity asset bundle

## API

```python
dbf.read_records(name: str) -> list[dict] | ErrorTuple
dbf.read_event_map() -> dict[int, str] | ErrorTuple
dbf.is_error(value) -> bool
dbf.error_message(value) -> str
```

`is_error` / `error_message` 继承自 `InfraModule`（`infra/base/`）。

返回值要么是正常数据，要么是哨兵错误元组。

### `dbf.read_records(name)`

根据 asset 名提取 Records 列表。

- 查找 `Assets/Game/DBF-Asset/<name>.asset`
- 成功 → `read_typetree()["Records"]`
- dbf 不存在 / 加载失败 / asset 不存在 → error tuple

```python
from src.infra.dbf import dbf

records = dbf.read_records("CARD_SET")
if dbf.is_error(records):
    tracker.fatal(dbf.error_message(records))
```

### `dbf.read_event_map()`

提取 EventMap asset 并构建 `{event_id: event_key}` 映射。

- 查找 `Assets/Game/DBF-Asset/EventMap.asset`
- 成功 → `dict(zip(data["m_Values"], data["m_Keys"]))`
- dbf 不存在 / 加载失败 / asset 不存在 → error tuple

```python
event_map = dbf.read_event_map()
if dbf.is_error(event_map):
    tracker.error(dbf.error_message(event_map))
```

`_env()` 用 `@lru_cache` 缓存——首次调用加载 dbf，后续复用。`read_records()` 用 `@lru_cache(maxsize=8)` 缓存常用 asset。dbf 文件不存在 / UnityPy 加载失败 / asset 不存在，统一返回 error tuple。模块不做 fatal、不打 log、不杀进程，全部交给调用方。


## 错误处理

dbf 模块不判级——所有失败（dbf 不存在、加载异常、asset 缺失）统一返回 error tuple。调用方读 `msg` 写 log，自行决定 fatal 或 error。

| 调用方 | CARD_SET | EventMap |
|--------|----------|----------|
| `set_registry` | `is_error` → fatal | `is_error` → error，`standard_event` 全部为空 |

## 资产目录

所有 dbf asset 的 container 路径均为 `Assets/Game/DBF-Asset/<name>.asset`。当前已知 asset：

| asset 名 | 消费者 |
|----------|--------|
| CARD | `card_raw` |
| CARD_TAG | `card_raw`、`card_tag` |
| CARD_SET_TIMING | `card_raw` |
| CARD_SET | `set_registry` |
| CARD_RACE | `tag_registry` |
| KEYWORD_TEXT | `tag_registry` |
| RELATED_CARDS | `card_related` |
| COUNTERPART_CARDS | `card_counterpart` |
| EventMap | `card_raw`、`set_registry` |

## 消费者

| 模块 | 用途 |
|------|------|
| `pipeline/card_raw/` | `read_records("CARD")`、`read_records("CARD_TAG")`、`read_records("CARD_SET_TIMING")`、`read_event_map()` |
| `pipeline/card_tag/` | `read_records("CARD_TAG")` |
| `pipeline/tag_registry/` | `read_records("CARD_RACE")`、`read_records("KEYWORD_TEXT")` |
| `pipeline/set_registry/` | `read_records("CARD_SET")`、`read_event_map()` |
| `pipeline/card_related/` | `read_records("RELATED_CARDS")` |
| `pipeline/card_counterpart/` | `read_records("COUNTERPART_CARDS")` |
