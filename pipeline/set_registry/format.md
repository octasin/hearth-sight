# set_registry — 数据格式

`set_registry.toml` 是系列定义注册表。管道从游戏数据源提取系列元数据，人可编辑 `name`、`is_wild`、`is_standard` 字段。格式约定是管道和编辑器的共享契约。

## 顶层结构

```toml
[metadata]
version = "36.0.0.245258"
core_hash = "5a4d5605..."
rotate_year = 2026
even_year_name = "甲虫年"
odd_year_name = "迅猛龙年"

[set.2]
name = "基本"
is_wild = true
is_standard = false
enum_name = "BASIC"
release_order = 1
is_collectible = true
is_expansion = false
craftable_when_wild = false
set_filter_event = "always"
standard_event = "pre_set_rotation_2021"
```

顶层节顺序：`[metadata]` → `[set.<id>]`，set 按 ID 升序。

## `[metadata]` 节

| 字段 | 类型 | 来源 | 说明 |
|------|------|------|------|
| `version` | string | PG `version` 表 | 管道上次处理的 `version_name` |
| `core_hash` | string | PG `version` 表 | 管道上次处理的 `core_hash` |
| `rotate_year` | int | 管道常量 | 当前游戏年份，用于 `is_standard` 推导 |
| `even_year_name` | string | GLUE.txt | 当前偶数年中文名 |
| `odd_year_name` | string | GLUE.txt | 当前奇数年中文名 |

`version` + `core_hash` 联合判重，语义与 `tag_registry` 一致。编辑器不修改 metadata 节。

## `[set.<id>]` 节

id 为系列 ID 数字的字符串形式（如 `"2"`）。来源：`CARD_SET` dbf 的 `m_ID`。TOML 中写为 bare key：`[set.2]`。

段内字段分两类：人工字段（人可编辑）在前，自动字段（管道每次全量覆盖）在后。

### 人工字段（人可编辑）

| 字段 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `name` | string | `""` | 系列中文显示名。管道解析出非空值时覆盖（游戏数据即为权威）。管道解析为空时保留已有非空值 |
| `aliases` | list\<string\> | 缺失 | 搜索别名 |
| `description` | string | 缺失 | 系列含义描述 |
| `is_wild` | bool | 推导值 | 是否可参与狂野构筑。管道对新系列推导默认值，已有记录绝对不覆盖 |
| `is_standard` | bool | 缺失 | 是否属于标准模式。管道对已知 `standard_event` pattern 自动写入；对其他/空则不写值（字段缺失）。消费端将缺失与 `false` 同等处理 |

### 自动字段（管道每次全量覆盖）

| 字段 | 类型 | 来源 | 说明 |
|------|------|------|------|
| `enum_name` | string | TAG_CARD_SET 枚举 | C# 枚举名，如 `ICECROWN`。查不到则字段缺失 |
| `release_order` | int | CARD_SET.`m_releaseOrder` | 发布顺序 |
| `is_collectible` | bool | CARD_SET.`m_isCollectible` | 是否可收藏 |
| `is_expansion` | bool | CARD_SET.`m_isExpansionCardSet` | 是否为扩展包系列 |
| `craftable_when_wild` | bool | CARD_SET.`m_craftableWhenWild` | 退环境后是否可合成 |
| `set_filter_event` | string | CARD_SET.`m_setFilterEvent` → EventMap | 收藏过滤事件 key。查不到则为 `""` |
| `standard_event` | string | CARD_SET.`m_standardEvent` → EventMap | 关联的 rotation 事件 key。供人参考判断 `is_standard`。查不到则为 `""` |

### `is_standard` 推导规则

`standard_event` 落入已知 pattern 时，管道写入计算值；不落入则字段缺失。

| `standard_event` | `is_standard` |
|------------------|---------------|
| `always` | true |
| `never` | false |
| `pre_set_rotation_N` | `N > rotate_year` |
| `post_set_rotation_N` | `N <= rotate_year` |
| 其他/空 | 不写（字段缺失） |

`rotate_year` = 2026 时：`pre_set_rotation_2027` → true（尚未退场），`pre_set_rotation_2026` → false（已退场）。

匹配不到已知 pattern 时——例如不规范的 event 名或空字符串——管道不写入 `is_standard`，留给人根据 `standard_event` 的原始值来判断。消费端将字段缺失视为 `false`。

### `is_wild` 推导规则

基于游戏 `CollectionManager.GetDisplayableCardSets()` 的判断逻辑，但省略了依赖服务端时间的 `IsEventActive(check)`：

```
is_wild = is_collectible
    AND set_id NOT IN (17, 1586, 1705)   # 游戏硬编码排除（HERO_SKINS、LETTUCE、未知）
    AND set_filter_event != "never"       # "never" 明确不可见，其余视为可见
```

`set_filter_event` 来自 `CARD_SET.m_setFilterEvent` → EventMap 解析。`"always"` / `pre_*` / `post_*` → 均视为可见。不认识的 event 值默认视为可见（倾向于多收录，由人工排除）。

仅对新系列推导默认值，已有记录绝对不覆盖。

## 读写规则

- **管道写入**：自动字段全量覆盖。人工字段——`name` 管道解析出非空时覆盖，解析为空时保留；`aliases` + `description` 旧 TOML 中已有非空值则保留，否则不写（key 缺失）；`is_wild` 首次写入默认值后保留；`is_standard` 已知 pattern 时写入，未知时不写
- **原子写入**：先写 `.tmp`，`os.replace()` 替换

## TOML 格式约定

- set key 不带引号：`[set.2]`
- 字段顺序：`name`、`aliases`、`description`、`is_wild`、`is_standard`（人工） → `enum_name`、`release_order`、`is_collectible`、`is_expansion`、`craftable_when_wild`、`set_filter_event`、`standard_event`（自动）
- 适用时才存在的字段不写占位（`aliases`、`description`、`enum_name` 缺失则不写，`is_standard` 不确定时不写）
