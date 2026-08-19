# card_asset_registry — CARD 字段注册表（infra 层）

`CardAssetRegistry` 继承 `TomlStore`，在 TOML 读写之上提供 name/aliases 反向索引和冲突检测。

数据格式见 `specs/schema/config/card_asset_registry.md`，编辑器见 `specs/web/editor/card_asset_registry.md`。

本 spec 仅覆盖 infra 层行为。

## 与 TagRegistry 的差异

| 属性 | TagRegistry | CardAssetRegistry |
|------|------------|-------------------|
| 主键 | `tag_id: int` | `field_name: str` |
| 数据节 | `data["tags"][id]` | `data["fields"][name]` |
| 索引值 | `dict[str, int]` | `dict[str, str]` |
| 额外索引源 | `game_tag_name` | 无 |

其余行为（碰撞检测、两阶段验证、空字符串删 key、`reload()` 失效）完全一致。

## 反向索引 `_index`

`@cached_property`，懒构建。结构：`{key_lower: field_name}`。

**数据源**（每个 field）：
- `meta.name` — display name
- `meta.aliases` — 别名列表

空字符串不纳入索引。所有 key 转为小写。

## API

```python
class CardAssetRegistry(TomlStore):
    def find_field(key: str) -> str | None: ...
    def check_name(key: str, exclude_field: str = "") -> str | None: ...
    def check_aliases(aliases: list[str], exclude_field: str = "") -> dict[str, str]: ...
    def set_name(field_name: str, name: str) -> None: ...
    def set_aliases(field_name: str, aliases: list[str]) -> None: ...
    def reload() -> None: ...
```

### `find_field(key)`

按 name / alias 查 field_name。输入忽略大小写。未找到返回 `None`。

### `check_name(key, exclude_field)`

检查名称是否可用。被其他 field 占用时返回那个 field_name，可用时返回 `None`。

### `check_aliases(aliases, exclude_field)`

批量检查。返回冲突项 `{alias: occupied_by_field}`。

### `set_name(field_name, name)`

安全修改 display name。`name == ""` 时 `pop("name")` 删 key。冲突抛 `ValueError`。

### `set_aliases(field_name, aliases)`

全量替换。两阶段验证，冲突时索引无部分污染。

### `reload()`

失效 `_index` 和 `data` 缓存。

## 单例

```python
from src.server.infra.card_asset_registry import card_asset_registry
```

模块级单例。路径 `config/card_asset_registry.toml`，实现在 `src/server/infra/card_asset_registry.py`。
