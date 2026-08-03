# infra/ — 服务层基础设施

写 server 代码前先看这里——你可能不需要新写的东西这里已经有了。

## 使用模式

所有 infra 模块导出**模块级单例**，进程生命周期内共享一份数据：

```python
from src.server.infra.tag_registry import tag_registry  # 已经是加载好的实例
```

服务启动时 `main.py` 负责调用 `.load()` 初始化 PG 缓存的模块。TOML 配置的模块首次访问时自动 `touch()`。

## 模块一览

### 枚举与常量

| 模块 | 单例 | 数据源 | 提供 |
|------|------|--------|------|
| `game_tag.py` | `GameTag` / `CardType` / `CardSet` | 手动维护 | tag ID 枚举、卡牌类型枚举、系列 ID 枚举。给裸数字起名，不要写 `47`，写 `GameTag.ATK` |
| `tag_label.py` | —（纯函数） | `tag_registry` + `tag_enum` | `resolve_tag_label(tag_id, value)` — tag 值翻译为人类可读标签。`resolve_tag_label_joined()` 是 bitfield 用 `\|` join 的包装版 |

### TOML 配置（TomlStore 子类）

这些模块读 `config/*.toml`，进程内缓存，支持原子写入：

| 模块 | 单例 | 配置文件 | 提供 |
|------|------|----------|------|
| `tag_registry.py` | `tag_registry` | `config/tag_registry.toml` | `find(name)` — 按 name/alias/game_tag_name 找 tag_id；`save()` / `reload()` |
| `card_asset_registry.py` | `card_asset_registry` | `config/card_asset_registry.toml` | `find(name)` — 按 name/alias 找 field_name；`save()` / `reload()` |
| `composite_registry.py` | `composite_registry` | `config/composites.toml` | 复合字段定义，被搜索的 `parser.py` / `sql_builder.py` 消费 |
| `special_field_registry.py` | `special_field_registry` | `config/special_fields.toml` | 特殊字段定义（系列、描述等），被搜索层消费 |
| `toml_store.py` | —（基类） | — | `TomlStore` — 惰性加载 + 原子写入的基类。新 registry 应继承它 |

所有 TomlStore 子类提供统一接口：`.data`（dict）、`.save()`（原子写回）、`.touch()`（首次加载）、`.reload()`（强制重读）。

### PG 缓存（启动时从数据库全量加载）

这些模块在 `main.py` 启动时调 `.load()`，之后零 DB 查询：

| 模块 | 单例 | 数据量 | 提供 |
|------|------|--------|------|
| `tag_enum.py` | `tag_enum` | ~466 行 / 15 variant | `get_label(variant, value)` — int → 中文标签；`parse_bitfield(variant, value)` — 位域解析；`get_labels(variant, value)` — 全 locale |
| `set_registry.py` | `set_registry` | 59 行 | `by_id(id)` / `by_enum(name)` — 系列查找；`display_name(set_id)` — 全 locale 显示名；`is_wild` / `is_standard` 布尔 |
| `card_race.py` | `card_race` | 12 行 | `by_race_id(id)` / `by_tag_id(tid)` — 种族↔tag 映射；`sorted_ids()` — 按 sort_order 排序的种族 ID 列表 |
| `keyword_text.py` | `keyword_text` | ~300 行 | `by_tag_id(tid)` → keyword name；`by_name("突袭")` → tag_id |
| `card_views.py` | `card_views` | ~10 行 | `by_id(id)` — 表格视图配置查找 |

### 基类

`toml_store.py` — `TomlStore`：惰性加载 + `atomic_write()` 原子写入 + `touch()` 首次加载 + `reload()` 强制重读。业务 registry 继承此类。

## 常见场景速查

**我要拿 tag 的中文名**
→ `resolve_tag_label(tag_id, value)` 或 `tag_enum.get_label(variant, value)`

**我要按名字找 tag_id**
→ `tag_registry.find("战吼")` 返回 `int | None`

**我要按前缀搜索字段名（补全）**
→ 四个 registry 都有 `prefix_search(prefix, limit=8)` → `[{name, type, detail}]`：
  `tag_registry.prefix_search("费")` — 返回 `[{name: "费用", type: "tag", detail: "tag #48 费用"}]`

**我要按名字找 card_asset 字段名**
→ `card_asset_registry.find("攻击力")` 返回 `str | None`

**我要区分职业/类型/稀有度/种族**
→ 用 `GameTag` 里的常量：`GameTag.CLASS`、`GameTag.CARD_TYPE`、`GameTag.RARITY`、`GameTag.RACE`

**我要新增一个 tag ID 常量**
→ 在 `game_tag.py` 的 `GameTag` 类里加一行

**我要新增一个注册表**
→ 继承 `TomlStore`，参考 `tag_registry.py` 的模式

**我要新增一个 PG 缓存**
→ 模仿 `card_race.py` 的模式：类里 `load(conn)` + 模块级单例 + `main.py` 启动时调 `.load()`
