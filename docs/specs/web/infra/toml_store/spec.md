# toml_store — TOML 文件懒加载基类

`TomlStore` 是所有 `config/` 下 TOML 注册表的基类。提供懒加载、原子写回、缓存失效。业务类继承它：

```python
class TagRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/tag_registry.toml")
```

## API

```python
class TomlStore:
    data: dict[str, Any]     # @cached_property, lazily loaded
    dirty: bool              # 写模式标记
    _path: Path              # 文件路径，子类可覆写

    def touch(self) -> None: ...   # 标记 dirty，不写盘（debounce 准备）
    def save(self) -> None: ...    # 立即原子写回
    def reload(self) -> None: ...  # 失效缓存，下次 .data 重新读盘
    def _read_file(self) -> dict: ...  # 子类可覆写的读盘钩子
```

### `data` — `@cached_property`

首次访问时读盘并缓存于实例 `__dict__`。后续访问直接返回缓存值，不重复读盘。加载时 `dirty = False`。

### `touch()`

标记 `dirty = True`，不写盘。配合 debounce 定时器使用：多次 `touch()` 后由定时器统一调一次 `save()`。

### `save()`

立即原子写回。无 `dirty` 检查——调用即写入。先写 `.tmp`，`os.replace()` 替换，最后 `dirty = False`。

### `reload()`

`del self.data` 失效 `@cached_property` 缓存，`dirty = False`。用于外部工具修改文件后强制重读。

### `_read_file()`

读盘钩子，返回解析后的 dict。子类覆写以处理文件不存在等特殊情况（如 `SchemaRegistry`）。

## 原子写入

```python
tmp = self._path.with_suffix(self._path.suffix + ".tmp")
with open(tmp, "wb") as f:
    tomli_w.dump(self.data, f)
os.replace(str(tmp), str(self._path))
```

## 写路径

| 模式 | 调用 | 场景 |
|------|------|------|
| 立即写 | `save()` | API handler 收到请求后直接落盘 |
| 防抖写 | `touch()` + 定时器 → `save()` | 批量编辑后统一写入 |

## 管线边界

**管线不使用本基类**（含任何子类）——管线是全量重建，懒加载缓存与原子
写回对它无收益；管线侧继续 `tomllib` / `tomli_w` 直读直写（`.old.toml`
备份保留在 step7_write，不进基类）。基类只服务服务层的编辑器单例
（判例与裁决见 decisions/implemented/architecture/
2026-07-26-registry-editor-toml-store.md）。

## 子类

| 类 | 文件 | 数据节 |
|----|------|--------|
| `TagRegistry` | `tag_registry.toml` | `[tags.<id>]` |
| `CardAssetRegistry` | `card_asset_registry.toml` | `[fields.<name>]` |
| `CompositeRegistry` | `composites.toml` | `[fields.<name>]` |
| `SchemaRegistry` | `composites.toml` | 同 `CompositeRegistry`，覆写 `data` 处理文件不存在 |
