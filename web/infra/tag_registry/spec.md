# tag_registry — Tag 注册表（infra 层）

`TagRegistry` 继承 `TomlStore`，在 TOML 读写之上提供 name/aliases 反向索引和冲突检测。

数据格式见 `specs/schema/config/tag_registry.md`，编辑器见 `specs/web/editor/tag_registry.md`。

本 spec 仅覆盖 infra 层行为：索引构建、名称查询、安全修改。

## 反向索引 `_index`

`@cached_property`，懒构建。结构：`{key_lower: tag_id}`。

**数据源**（每个 tag）：
- `meta.name` — display name
- `meta.game_tag_name` — C# 枚举名
- `meta.aliases` — 别名列表

空字符串不纳入索引。所有 key 转为小写。

## API

```python
class TagRegistry(TomlStore):
    def find_tag(key: str) -> int | None: ...
    def check_name(key: str, exclude_tag_id: int = 0) -> int | None: ...
    def check_aliases(aliases: list[str], exclude_tag_id: int = 0) -> dict[str, int]: ...
    def set_name(tag_id: int, name: str) -> None: ...
    def set_aliases(tag_id: int, aliases: list[str]) -> None: ...
    def reload() -> None: ...
```

### `find_tag(key)`

按 name / game_tag_name / alias 查 tag_id。输入忽略大小写。未找到返回 `None`。

### `check_name(key, exclude_tag_id)`

检查名称是否可用。被其他 tag 占用时返回那个 tag_id，可用时返回 `None`。`exclude_tag_id` 排除自身。

### `check_aliases(aliases, exclude_tag_id)`

批量检查。返回冲突项 `{alias: occupied_by_tag_id}`。全部可用返回 `{}`。

### `set_name(tag_id, name)`

安全修改 display name。规则：
1. `name == old` → no-op
2. `name` 非空 → 检查冲突 → 写 `_index` → 写 `data`
3. `name == ""` → `pop("name")` 删 key，不写 `_index`
4. 旧 name 从 `_index` 删除

冲突时抛 `ValueError`，不修改 `_index` 和 `data`。

### `set_aliases(tag_id, aliases)`

全量替换别名列表。两阶段：
1. **验证阶段**：遍历所有新 alias，任一冲突即抛 `ValueError`，不写任何索引
2. **写入阶段**：全部通过后写入 `_index` → 写 `data` → 清理不在新列表中的旧 alias

冲突时索引无部分污染。

### `reload()`

`del self._index` 失效索引缓存，调用 `super().reload()` 失效 data 缓存。下次访问两者均重新构建。

## 单例

```python
from src.server.infra.tag_registry import tag_registry
```

模块级单例，进程内共享。路径 `config/tag_registry.toml`，实现在 `src/server/infra/tag_registry.py`。
