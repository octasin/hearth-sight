# set_registry — 系列元数据缓存

`server/infra/set_registry` — `set_registry` PG 表的内存缓存（59 行）。
服务启动时全量加载，提供 `set_id ↔ enum_name` 双向查找、按 `release_order` 排序的全集列表、`is_wild` / `is_standard` 读写。

## API

```python
from src.server.infra.set_registry import set_registry

sr = set_registry

# 读
sr.get(set_id) -> dict[str, Any] | None
sr.find_by_enum(enum_name) -> int | None
sr.find_by_name(name) -> int | None
sr.name(set_id) -> dict[str, str]
sr.all() -> list[dict[str, Any]]

# 写
sr.set_wild(set_id, value: bool) -> None
sr.set_standard(set_id, value: bool) -> None

# 生命周期
sr.reload() -> None
len(sr) -> int
set_id in sr -> bool
```

### `sr.get(set_id)`

`set_id → 行 dict`。不存在返回 `None`。

```python
sr.get(3)
# → {"set_id": 3, "enum_name": "EXPERT1", "is_wild": False,
#     "is_standard": False, "release_order": 3, ...}
```

返回内部 dict 引用——调用方不应修改。

### `sr.find_by_enum(enum_name)`

C# 枚举名 `enum_name → set_id`。不存在返回 `None`。

```python
sr.find_by_enum("EXPERT1")  # → 3
sr.find_by_enum("CLASSIC")  # → None（enum_name 是 EXPERT1 不是 CLASSIC）
```

仅索引 `enum_name` 不为 NULL 的 set。

### `sr.find_by_name(name)`

按显示名搜索，范围 zhCN + enUS，大小写不敏感。不存在返回 `None`。

```python
sr.find_by_name("经典")     # → 3
sr.find_by_name("Classic")  # → 3
sr.find_by_name("classic")  # → 3
```

同一 label 映射到多个 set_id 时（如"经典"→[3, 1646]），保留最小的 set_id。

### `sr.name(set_id)`

返回 set 的显示名，14 locale 全量 dict。数据源为 `tag_enum` 表 `s_cardSetNames` variant。

```python
sr.name(3)   # → {"zhCN": "经典", "enUS": "Classic", "deDE": "Klassik", ...}
sr.name(999) # → {}
```

set 在 `tag_enum` 中无对应条目时返回空 dict。

### `sr.all()`

全集列表，按 `release_order` 升序排列。返回 list of dict copies。

```python
sets = sr.all()
# → [{"set_id": 4, ...}, {"set_id": 5, ...}, {"set_id": 3, ...}]
```

### `sr.set_wild(set_id, value)` / `sr.set_standard(set_id, value)`

写 PG `set_registry` 表对应行的 `is_wild` / `is_standard` 布尔列，成功后更新缓存。

- PG 写入失败（`rowcount == 0`）→ `KeyError`
- PG 提交失败（连接断开等）→ 异常传播，缓存不更新

```python
sr.set_wild(3, True)
sr.set_standard(3, False)
```

### `sr.reload()`

清空缓存，从 PG 全量重新加载。管线更新 `set_registry` 或 `tag_enum` 后调用。

## 数据源

`_load()` 执行两条 PG 查询：

1. `SELECT ... FROM set_registry ORDER BY release_order, set_id` → `_by_id` + `_by_enum` + `_order`
2. `SELECT value, (label)."<14 locales>" FROM tag_enum WHERE variant = 's_cardSetNames'` → `_names` + `_by_name`

## 写操作路径

`set_wild` / `set_standard` → `_update_bool(column, value)`：

1. `UPDATE set_registry SET {column} = %s WHERE set_id = %s`
2. `rowcount == 0` → `KeyError`
3. `COMMIT` 失败 → `ROLLBACK` + raise
4. 成功后 `self._by_id[set_id][column] = value`

PG 先写、缓存后更新——PG 失败不会污染缓存。

## 消费者

| 模块 | 用途 |
|------|------|
| `server/api/sets.py` | set 列表/搜索/编辑 API |
| `server/api/card_details/` | card detail 的 set_info 段（名、wild/standard 状态） |
| `server/search/` | 搜索字段注册，按 set 过滤 |
| `server/card_schema/codegen.py` | card VIEW 生成 |
