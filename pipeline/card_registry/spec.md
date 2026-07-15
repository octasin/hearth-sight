# card_registry — CARD asset 字段映射

扫描 CARD.asset 的所有字段，标注每个字段的 DB 存储位置和类型，产出 `config/card_registry.toml`。人手补充中文名和别名后，搜索注册表、详情面板、表格列定义统一从此文件读取 card 字段信息。

> **边界**：card_registry 只映射 CARD.asset 的字段。set 派生字段（`系列`、`is_standard`）和 card_text 渲染产物（`描述`）不属于此文件——它们由未来更大的 card_schema / card_display 统一定义。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `version_id` | PG `version` 表 | 由 `pipeline/version/` 管道写入 |
| CARD asset | `infra/dbf/` | `read_records("CARD")` 取第一条即可（字段结构全局一致） |

## 输出 — config/card_registry.toml

格式定义见 `specs/schema/config/card_registry.md`。

---

## 处理流程

### 1. 版本检测

```sql
SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

若 `config/card_registry.toml` 已存在且 `metadata.version` + `metadata.core_hash` 与当前匹配 → 跳过，正常退出。

### 2. 加载现有 TOML

解析 `config/card_registry.toml`（不存在则为空）。

提取每个已存在字段的 `name`、`aliases`、`description`——这三个属性需在下游步骤中保留。

### 3. 读取 CARD asset 字段

调用 `dbf.read_records("CARD")`。`dbf.is_error(records)` → fatal。

取第一条记录，遍历所有 key，得到 27 个字段名。

### 4. 字段分类

对每个字段名，按以下规则确定 `type`：

| 条件 | type |
|------|------|
| 值为 dict，含 `m_locValues` 键 | `locale_string` |
| 字段名以 `Event` 结尾，值为 int | `string`（管道在 card_raw 中已转为事件名） |
| 值为 int | `number` |
| 值为 str | `string` |

按以下硬编码映射表确定 `storage`：

#### card_raw 列（3 个字段——已被管道抽到 card_raw 表的独立列）

| 字段 | storage |
|------|---------|
| `m_ID` | `card_raw.dbf_id` |
| `m_noteMiniGuid` | `card_raw.guid` |
| `m_artistName` | `card_raw.artist_name` |

#### locale_text 列（4 个字段——管道内联为 card_raw 的 locale_text 复合列）

| 字段 | storage |
|------|---------|
| `m_name` | `card_raw.name` |
| `m_shortName` | `card_raw.short_name` |
| `m_flavorText` | `card_raw.flavor_text` |
| `m_howToGetCard` | `card_raw.how_to_get` |

#### card_text 列（2 个字段——文本模板被管道存入 card_text 表）

| 字段 | storage |
|------|---------|
| `m_textInHand` | `card_text.raw_text` |
| `m_cardTextBuilderType` | `card_text.text_builder_type` |

#### card_raw.data JSONB（其余字段——未被抽到独立列，保留在 JSONB 中）

未被上述三张表抽取的字段，storage 统一为 `card_raw.data.<field_name>`（如 `m_suggestionWeight` → `card_raw.data.m_suggestionWeight`），无需逐一硬编码。当 card_raw 管道新增独立列时，在上方对应表中添加映射即可覆盖默认值。

> Event 字段在 card_raw 管道中已通过 EventMap 转为事件名字符串。JSONB 中存的是事件名（str），不是原始整数 ID。所以 type = `string`，不是 `number`。

> 硬编码映射表 vs 默认 fallback：只有被抽到独立列的 8 个字段需要硬编码映射（与 `card_raw/_clean.py` 的列抽取决策同步）。其余字段自动 fallback 到 `card_raw.data.<field_name>`——CARD asset 新增字段无需更新 card_registry 代码。当 card_raw 管道新增独立列时，在上方对应表中添加映射即可。

### 5. 合并

对于 CARD asset 中当前存在的每个字段：

- `type`、`storage` → 管道写入（每次全量覆盖）
- `name`、`aliases`、`description` → 若步骤 2 已有非空值则保留；否则不写（key 在 TOML 中缺失）

CARD asset 中已消失但旧 TOML 中存在的字段 → 保留不动（不删除）。

### 6. 写入

原子写入：先写 `config/card_registry.toml.tmp`，再 `os.replace()` 到正式路径。用 `src/infra/toml_format.py` 统一 TOML 序列化。

---

## 日志与错误处理

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD asset 缺失 |

错误处理简单——card_registry 只读一条 CARD 记录做字段发现，不需要复杂的验证逻辑。

---

## 消费者

| 模块 | 用途 |
|------|------|
| `server/search/registry.py` | `build_registry()` 读取 card_registry.toml，构建 `card_fields` 查找表，替代当前硬编码的 6 个 FieldDef |
| `server/search/sql_builder.py` | 从 `FieldDef.storage` 读取表名和列名，替代 `_card_field_path()` 的硬编码映射 |
| 详情面板（未来） | 读取 `name` 非空的字段列表，决定 drawer 中展示哪些 card 信息 |
| 表格列定义（未来） | 读取 `name` 非空的字段列表，作为可选列 |

## 管道恢复策略

idempotent——版本检测通过则跳过。强制重新生成：删除 `config/card_registry.toml` 后重跑。
