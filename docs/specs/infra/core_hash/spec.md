# core_hash — 游戏数据文件内容哈希

对决定卡牌数据的两个关键文件集合（`dbf.unity3d` + `Strings/`）计算内容哈希。供 `pipeline/version/` 使用，写入 PG `version.core_hash`；下游 asset 管道通过比对 `core_hash` 判断数据是否变化，决定跳过还是重跑。

## 前置依赖

- `infra/paths/` — 定位 `<install_path>/Data/Win/dbf.unity3d` 和 `<install_path>/Strings/`

## API

```python
core_hash.compute() -> str | ErrorTuple
core_hash.is_error(value) -> bool
core_hash.error_message(value) -> str
```

`is_error` / `error_message` 继承自 `InfraModule`（`infra/base/`）。

返回值要么是 32 位小写 hex 字符串，要么是哨兵错误元组。

### `core_hash.compute()`

计算 `md5(dbf.unity3d 字节 + Strings/ 全部文件字节)`，返回 hex 摘要。

```python
from src.infra.core_hash import core_hash

h = core_hash.compute()
if core_hash.is_error(h):
    tracker.fatal(core_hash.error_message(h))
```

## 计算规则

```
md5(read_bytes(dbf.unity3d) + concat_all_files_in_path_order(Strings/))
```

`Strings/` 下所有文件递归遍历，按完整路径（`<install_path>/Strings/` 下的相对路径）字母序升序排列，依次读取字节后拼接。目录项跳过。

`dbf.unity3d` 总是在 `Strings/` 之前。

`compute()` 用 `@lru_cache(maxsize=1)` 缓存——同一进程内多次调用返回同一结果，不重复读取文件。分块读取（64KB）避免大文件一次性加载到内存。文件按路径字母序排列保证确定性。

## 错误处理

模块不判级、不打 log——所有失败统一返回 error tuple，由调用方决定处理方式。

| 场景 | 行为 |
|------|------|
| `paths.game()` 失败 | 通过 `_bubble()` 转成自己的哨兵后 bubble up |
| `dbf.unity3d` 不存在 | error tuple |
| `Strings/` 不存在或非目录 | error tuple |

## 消费者

| 模块 | 用途 |
|------|------|
| `pipeline/version/` | 调用 `compute()` 获取 `core_hash`，写入 PG `version` 表 |
| `pipeline/full_cs/` | 调用 `compute()` 获取 `core_hash`，与上次对比决定是否重新反编译 |

> 下游 asset（`tag_registry`、`set_registry` 等）从 PG `version` 表读取 `core_hash` 做跳过判断，不直接调用本模块。
