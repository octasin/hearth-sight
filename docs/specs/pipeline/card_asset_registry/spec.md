# card_asset_registry — CARD asset 字段映射

扫描 CARD.asset 的所有字段，标注每个字段的类型，产出 `config/card_asset_registry.toml`。人手补充中文名和别名后，搜索注册表、详情面板、表格列定义统一从此文件读取 card 字段信息。所有字段映射到 `card_asset_data` 表，PG 列名 = `field_name.lower()`。

> **边界**：card_asset_registry 只映射 CARD.asset 的字段。set 派生字段（`系列`、`is_standard`）和 card_text 渲染产物（`描述`）不属于此文件——它们由 `config/special_fields.toml` 声明 + 搜索/展示层代码实时处理（见 `specs/web/search/sql_builder.md`）。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `version` | PG `version` 表 + 游戏文件 | 由 `infra/version_check/` 计算 |
| CARD asset | `infra/dbf/` | `read_records("CARD")` 取第一条即可（字段结构全局一致） |

## 输出 — config/card_asset_registry.toml

格式定义见 `specs/schema/config/card_asset_registry.md`。

---

## 处理流程

### 1. 版本检测

计算当前 `version_name` + `core_hash`。若 `config/card_asset_registry.toml` 已存在且 `metadata` 匹配 → 跳过。

### 2. 加载现有 TOML

解析 `config/card_asset_registry.toml`（不存在则为空）。提取每个已存在字段的 `name`、`aliases`、`description`——这三个属性需在下游步骤中保留。

### 3. 读取 CARD asset 字段

调用 `dbf.read_records("CARD")`。`dbf.is_error(records)` → fatal。取第一条记录，遍历所有 key。

### 4. 字段分类

对每个字段名，按以下规则确定 `type`：

| 条件 | type |
|------|------|
| 值为 dict，含 `m_locValues` 键 | `locale_string` |
| 字段名以 `Event` 结尾，值为 int | `string`（管道在 card_asset_data 中已转为事件名） |
| 值为 int | `number` |
| 值为 str | `string` |

所有字段映射到 `card_asset_data` 表，PG 列名 = `field_name.lower()`。无需 `storage` 字段。

### 5. 合并

对于 CARD asset 中当前存在的每个字段：

- `type` → 管道写入（每次全量覆盖）
- `name`、`aliases`、`description` → 若步骤 2 已有非空值则保留；否则不写（key 在 TOML 中缺失）

CARD asset 中已消失但旧 TOML 中存在的字段 → 保留不动（不删除）。

### 6. 写入

原子写入 + **读回守卫**（W3 ②）：写 `.tmp` → `tomllib` 解析回来 → 断言活文件基线中每个
非空人工字段（`name`/`aliases`/`description`）在解析结果里逐键值不变、非空总数不降
（`infra/registry_guard`）→ 过了才把活文件挪 `.old.toml`、tmp 上位；断言失败 fatal、
活文件原地未动。人工字段保全由此从合并代码的期望升级为机械保证。

---

## 日志与错误处理

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD asset 缺失 |

---

## 消费者

| 模块 | 用途 |
|------|------|
| `server/search/registry.py` | `build_registry()` 读取 card_asset_registry.toml，构建 `card_fields` 查找表 |
| `server/api/cards.py` | 按 card_asset_registry 的 `order` 排序，查询 `card_asset_data` 列构造响应 |
| 详情面板（未来） | 读取 `name` 非空的字段列表，决定展示哪些 card 信息 |
| 表格列定义（未来） | 读取 `name` 非空的字段列表，作为可选列 |

## 管道恢复策略

idempotent——版本检测通过则跳过。强制重新生成：删除 `config/card_asset_registry.toml` 后重跑。
