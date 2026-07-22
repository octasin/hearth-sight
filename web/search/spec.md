# search — 卡牌搜索查询语言

单文本输入框完成复杂的卡牌筛选。空格=OR, `&`=AND, `:` 限定字段, `!` 取反, `「」` 字段作用域。简单搜索（`火球`）直接工作；高级语法按需发现，无需查手册。

> 旧版 Lua 工具的迷你查询语言 + JSONB 实现 → 移植到新窄表架构。语法保持不变，SQL 翻译层从 JSONB 深层取值改为窄表 JOIN。

## 查询语法

### 基本结构

```
query       = or_group *(SP or_group)
or_group    = and_unit *("&" and_unit)
and_unit    = field_unit / text_unit
field_unit  = field_name (":" / "：") ["!"] value
            / field_name (":" / "：") ["!"] "「" or_group "」"
text_unit   = value
```

| 运算符 | 语义 | 示例 |
|--------|------|------|
| 空格 | OR | `火球 寒冰` → 名称含火球或寒冰 |
| `&` | AND（优先级高于空格） | `火球&法术` → 名称同时含火球和法术 |
| `:` / `：` | 字段限定 | `费用:5` → cost = 5 |
| `!` / `！` | NOT（仅用于 `:` 后值前） | `类型:!法术` → 类型不为法术 |
| `「」` | 字段作用域 | `职业:「法师 牧师」` → 职业:法师 OR 职业:牧师 |

- `!` 在无字段限定时永远是字面标点，不当 NOT 解析。`!火球` 搜索文本包含 `"!火球"` 的卡牌
- 冒号仅在前缀匹配已知字段名时才当分隔符——否则整段降级为全文搜索

### 值格式

**数值**（type=number）：

| 格式 | 示例 | 含义 |
|------|------|------|
| `n` | `费用:3` | = n |
| `>n` | `费用:>5` | > n |
| `<n` | `费用:<3` | < n |
| `>=n` / `<=n` | `费用:>=5` | ≥ / ≤ |
| `n-m` | `费用:1-3` | BETWEEN n AND m |
| `n\|m\|...` | `费用:0\|3\|7` | = n OR m OR ... |
| `null` | `费用:null` | tag 不存在 |
| `n?` | `费用:0?` | = n OR tag 不存在 |

`n?` 是一个原子表达式——`0?` 意为"tag_value = 0 或该 tag 在卡牌上不存在"（炉石 tag 缺失即等价于默认值，通常为 0）。`100?` 同理——"tag_value = 100 或 tag 不存在"。`?` 只贴数字，不能贴操作符——`>5?` 非法。想表达">5 或不存在"时写 `>5|null`。

**枚举**（type=enum）：值与枚举标签精确匹配（不区分大小写）。输入值不匹配任何已知标签 → 报 warning。

```
稀有度:传说
法术派系:火焰
类型:!英雄
```

**布尔**（type=boolean）：

```
可收藏:true
is_standard:false
```

**字符串**（type=string）：

| 格式 | 示例 | 含义 |
|------|------|------|
| `substring` | `描述:战吼` | ILIKE %战吼% |
| `=value` | `名称:=火球术` | 精确等于 |
| `^value` | `名称:^炎` | 前缀匹配 |
| `/regex/` | `描述:/\\$\\d+/` | 正则匹配 |

**全文搜索**（无字段限定）：同时搜索名称（zhCN+enUS）、描述文本（plain_text zhCN+enUS）、GUID。纯数字输入额外触发 dbf_id 精确匹配。

```
火球           → 名称/描述/GUID 含"火球"
12345          → 同上 + dbf_id = 12345
```

### 引号与转义

- **`"..."` / `"..."` / `"..."` / `"..."`** — 字面文本。内部空格、`&`、`:`、`|` 失去语法含义
- **`「」`** — 字段作用域。内部保留完整语法，所有条件共享冒号前的字段名
- **`\`** — 转义紧跟的一个字符

`「」` 在卡牌正文中零出现，输入法可直接打出。

### 错误恢复

解析器不因非法输入崩溃。无法解析的单元被丢弃并在响应中附带警告，合法部分照常执行：

| 情况 | 行为 |
|------|------|
| 未闭合的引号 / 「」 | 丢弃该 unit |
| `&` 在头尾 | 丢弃孤立的 `&` 及关联 unit |
| 冒号后无值 | 该字段限定不生效 |
| 数值/正则格式非法 | 丢弃该 unit |

---

## 字段注册表

字段名按优先级查找：Tag 名称 + 别名（来自 `tag_registry.toml` 的 `tags.<id>.name` + `tags.<id>.aliases`）/ Card 字段 / 别名 / Set 字段 / 特殊字段。大小写不敏感。

### 字段来源 → 数据表映射

新版架构从窄表获取数据，不再走 JSONB：

| 来源 | 旧查询路径 | 新表 / 列 | 说明 |
|------|-----------|-----------|------|
| `tag` | `cr.data->'tags'->>'N'::int` | `card_tag` JOIN `WHERE tag_id = N` | 所有 tag 字段走此表 |
| `card` (多语言) | `cr.data->'CARD'->'m_name'->>'zhCN'` | `card_raw` locale_text 列 | 名称、短名、描述原文 — `(cr.name)."zhCN"` 等 |
| `card_text` | `ct_zh.plain_text` | `card_text` locale_text 列 | 渲染后描述文本 — `(ct.plain_text)."zhCN"` 等 |
| `set` | `cr.data->>'set_id'::int` | `card_raw.set_id` 列 | 直接取列 |
| `special` (dbfid) | `cr.dbf_id` | `card_raw.dbf_id` 列 | 直接取列 |
| `special` (guid) | `cr.data->'CARD'->>'m_noteMiniGuid'` | `card_raw.guid` 列 | 直接取列 |

### Tag 字段

**正常路径**（`职业:法师`、`费用:>5`）：走 `tag_lookup` → 名字匹配 FieldDef → dispatch 到对应类型的 SQL 生成器。合成字段（职业、种族）自动展开——`职业:法师` 永远同时查 tag199 + tag476，不存在"只查 tag199 的职业"路径。

**裸 tag 路径**（`tag199:3`、`tag476:>0`）：`tag{id}` 是 `source="tag_raw"` 的独立 FieldDef，不参与枚举翻译或合成展开，始终走数值比较。用于调试、原始值对比、查询不会被合成逻辑覆盖的 tag。

主名来自 `tags.<id>.name`，别名来自 `tags.<id>.aliases`（管道自动组合 `[game_tag_name.lower(), game_tag_name.upper()]`，人可增删）。`tag{id}` 不在 aliases 中——搜索器内建为裸数值路径（`source="tag_raw"`），跳过枚举翻译和合成展开。类型推导（从 tag_registry 的 tag type 映射到搜索 type）：

| tag_registry type | 搜索 type | 解析方式 |
|-------------------|----------|---------|
| `scalar` | `number` | 数值比较 |
| `bool` | `boolean` | true/false |
| `enum` | `enum` | 枚举标签匹配 |
| `bitfield` | `bitfield` | bit 位检测 |
| `card_id` / `deck_id` / `subset_id` / `tag_id` | `number` | 数值比较（引用 ID） |
| `unknown` | `number` | 退化到数值比较 |

合成字段在后端 sql_builder 硬编码展开。当前有两个：

**职业**（tag 199 + tag 476 bitmask）。多职业卡不在 tag 199 上重复记录，而是用 tag 476 的 bitmask 编码每一位对应一个职业（bit 0 = 职业 1, bit 1 = 职业 2, ...）。单职业卡只有 tag 199。

```
职业:法师    → (tag199 = «法师_id») OR ((tag476 >> («法师_id» - 1)) & 1 = 1)
职业:中立    → tag199 = «中立_id» AND (tag476 IS NULL OR tag476 = 0)
职业:!法师   → NOT (tag199 = «法师_id» OR ((tag476 >> («法师_id» - 1)) & 1 = 1))
```

当用户查的枚举值是"中立"时额外排除 tag 476 非空的卡（纯中立，不含多职业）。其他枚举值不排除多职业。

**种族**（tag 200 + isRaceTags）。多种族卡用独立的布尔 tag 标记（如 tag 1440 代表"也是野猪人"），这些 tag 通过在 `tag_registry.toml` 中带 `race_id` 字段识别。

```
种族:野猪人  → (tag200 = «野猪人_id») OR (tag«野猪人_tag_id» = 1)
```

### Card 原始字段

| 字段名 | 类型 | 数据表 | 说明 |
|--------|------|--------|------|
| m_name | string（多 locale） | `card_raw.name` locale_text 列 | 卡牌名称 |
| m_textInHand | string（多 locale） | `card_text.raw_text` locale_text 列 | 原始模板文本 |
| m_flavorText | string（多 locale） | `card_raw.flavor_text` locale_text 列 | 趣味描述 |
| m_howToGetCard | string（多 locale） | `card_raw.how_to_get` locale_text 列 | 获取方式 |
| m_artistName | string | `card_raw.artist_name` 列 | 画师署名（单字符串，非多语言） |

### 别名

| 别名 | 指向 |
|------|------|
| 名称 / name | `(card_raw.name)."zhCN"` + `(card_raw.name)."enUS"` |
| 描述 / text | `(card_text.plain_text)."zhCN"` + `(card_text.plain_text)."enUS"` |
| 模板 / raw_text | `(card_text.raw_text)."zhCN"` + `(card_text.raw_text)."enUS"` |
| 艺术家 / artist | `card_raw.artist_name` |

### Set 字段

| 字段名 | 类型 | 数据源 |
|--------|------|--------|
| set_id | number | `card_asset_data.set_id` |
| 系列 / set / cardset | enum | `set_registry.toml` → `card_asset_data.set_id` |
| is_standard | boolean | `set_registry.toml` → `card_asset_data.set_id` IN set_ids |
| is_wild | boolean | `set_registry.toml` → `card_asset_data.set_id` IN set_ids |

### 特殊字段

| 字段名 | 类型 | 数据源 |
|--------|------|--------|
| dbfid / dbf_id / id | number | `card_asset_data.m_id` |
| guid | string | `card_asset_data.m_noteminiguid` |

### 查找表

`field_registry` 启动时从 `tag_registry.toml` + `set_registry.toml` 构建以下不可变查找结构。解析和 SQL 翻译全程只用这些表，不查文件、不查数据库。

| 查找表 | 类型 | 来源 | 用途 |
|--------|------|------|------|
| `tag_lookup` | `dict[str, int]` | `tags.<id>.name` + `tags.<id>.aliases` | `"费用"` → 48, `"cost"` → 48 |
| `enum_labels` | `dict[int, dict[str, int]]` | `metadata.<key>.values`（取并集 `{**fallback, **values}`，反转 key/value） | `{199: {"法师": 3, "牧师": 5, ...}, 200: {"野兽": 20, ...}, ...}` |
| `race_tag_map` | `dict[int, int]` | `tags.<id>.race_id` | `{93: 1440}` — race_id → isRaceTag 的 tag_id，种族合成字段展开用 |
| `set_lookup` | `dict[str, int]` | `set_registry.toml` `[set.<id>].name` → id | `"酒馆战棋"` → 1453 |
| `set_standard_ids` | `list[int]` | `set_registry.toml` `[set.<id>].is_standard = true` | `is_standard:true` → `set_id IN (...)` |
| `set_wild_ids` | `list[int]` | `set_registry.toml` `[set.<id>].is_wild = true` | `is_wild:true` → `set_id IN (...)` |
| `card_fields` | `dict[str, FieldDef]` | 硬编码 | `"名称"` → FieldDef(source=card, path=name), `"描述"` → FieldDef(source=card_text) |
| `special_fields` | `dict[str, FieldDef]` | 硬编码 | `"dbfid"` → FieldDef(source=special), `"guid"` → FieldDef(source=special) |

> `enum_labels` 的 key 是 tag_id（不是 metadata key 名），因为搜索解析时已经通过 `tag_lookup` 拿到了 tag_id，直接用 tag_id 查值更直接。

合成字段的展开信息（`synthetic.mode`、`synthetic.multi_tag`）挂在对应 tag 的 `FieldDef` 上，不单独建表。

### 完整翻译链路

```
用户输入: "职业:法师&费用:>5"
    │
    ▼ tag_lookup
"职业" → tag_id=199, "费用" → tag_id=48
    │
    ▼ enum_labels[199]
"法师" → 3
    │
    ▼ parser → AST
FieldNode(field="职业", tag_id=199, value=3)
FieldNode(field="费用", tag_id=48, op=">", value=5)
    │
    ▼ sql_builder（纯函数）
WHERE (t199.tag_value = 3 OR ((t476 >> 2) & 1 = 1))  ← 合成字段自动展开
  AND t48.tag_value > 5
```

---

## SQL 翻译

查询 AST → 参数化 SQL WHERE。所有用户值通过 psycopg2 `%(name)s` 绑定，杜绝注入。base table 始终为 `card_asset_data cr`。

JOIN 策略：

| 表 | JOIN 类型 | 原因 |
|----|----------|------|
| `card_text` | LEFT | 展示列，部分卡可能无渲染文本 |
| `card_tag` | EXISTS / NOT EXISTS 子查询 | 正向过滤（`费用:>5`）、null（`费用:null`）、n?（`费用:0?`）统一用 EXISTS 模式，FROM 子句不出现 card_tag |

locale 维度已从行变为列（`locale_text` composite type），不再需要按 locale 做多次 JOIN。card 多语言字段直接在 `card_asset_data` 上通过 `(cr.m_name)."zhCN"` / `(cr.m_name)."enUS"` 访问。

### Base query shape

```sql
SELECT cr.m_id AS dbf_id, ...
FROM card_asset_data cr
LEFT JOIN card_text ct ON cr.version_id = ct.version_id AND cr.m_id = ct.dbf_id
WHERE cr.version_id = %(version_id)s
  AND ...
```


### 字段类型 → SQL 规则

所有 tag 字段统一用 `EXISTS (SELECT 1 FROM card_tag t WHERE ... AND t.tag_id = N AND t.tag_value <op> <param>)` 模式，合成字段附加额外子句（如职业同时检查 tag 199 + tag 476 bitmask）。

| 值格式 | SQL 模式 |
|--------|---------|
| number / enum | `EXISTS ... t.tag_value = %(p)s` |
| number + op (`>`, `<`, `>=`, `<=`) | `EXISTS ... t.tag_value <op> %(p)s` |
| `n-m` | `EXISTS ... t.tag_value BETWEEN %(p1)s AND %(p2)s` |
| `n|m|...` | `EXISTS ... t.tag_value IN (%(p1)s, %(p2)s, ...)` |
| boolean `true` | `EXISTS ... t.tag_value = 1` |
| boolean `false` | `EXISTS ... t.tag_value = 0` 或 `NOT EXISTS`（视语义） |
| `null` | `NOT EXISTS (SELECT 1 FROM card_tag t WHERE ... AND t.tag_id = N)` |
| `n?` | `(EXISTS ... t.tag_value = n) OR NOT EXISTS (... t.tag_id = N)` |

card_raw locale_text 字段（如 `name`）和 card_text 字段跨中英文双 locale 匹配（子串 ILIKE、精确 =、前缀 ILIKE）。set / special 字段直接取 `card_raw` 列（`cr.set_id`、`cr.dbf_id`、`cr.guid`）。

全文搜索同时查 `(cr.name)."zhCN"`、`(cr.name)."enUS"`、`(ct.plain_text)."zhCN"`、`(ct.plain_text)."enUS"`、`cr.guid`（ILIKE），纯数字输入额外加 `cr.dbf_id` 精确匹配。

### JOIN 检测

解析 AST 后判断需要哪些 JOIN：

| 条件 | 需要的 JOIN |
|------|-----------|
| 包含 tag source 字段 | `card_tag`（按 tag_id，可能多个 JOIN） |
| 包含 card source 字段 | 无需额外 JOIN（locale_text 列已在 `card_raw` 上，`artist_name` 也在 `card_raw`） |
| 包含 card_text source 字段 | `card_text`（单表，无需 locale 过滤） |
| 全文搜索 | `card_text`（名称查 `card_raw` locale_text 列，描述查 `card_text` locale_text 列） |
| 仅 set / special 字段 | 无需额外 JOIN（`card_raw` 自身列） |

---

## API

### `GET /api/search/fields`

返回可搜索字段列表，供前端自动补全。响应来自 `tag_registry.toml` + card schema + set_registry.toml，运行时动态生成。

```json
{
  "fields": [
    {"name": "费用", "aliases": ["cost", "COST"], "type": "number", "source": "tag", "tag_id": 48},
    {"name": "职业", "aliases": ["class", "CLASS"], "type": "enum", "source": "tag", "tag_id": 199, "values": {"12": "中立", "3": "法师", ...}},
    {"name": "可收藏", "aliases": ["collectible"], "type": "boolean", "source": "tag", "tag_id": 321},
    {"name": "m_name", "aliases": ["名称", "name"], "type": "string", "source": "card"},
    {"name": "描述", "aliases": ["text"], "type": "string", "source": "card_text"},
    {"name": "set_id", "aliases": [], "type": "number", "source": "set"},
    {"name": "系列", "aliases": ["set", "cardset"], "type": "enum", "source": "set", "values": {"3": "经典", "17": "核心", ...}},
    {"name": "is_standard", "aliases": [], "type": "boolean", "source": "set"},
    {"name": "is_wild", "aliases": [], "type": "boolean", "source": "set"},
    {"name": "dbfid", "aliases": ["dbf_id", "id"], "type": "number", "source": "special"}
  ]
}
```

无需认证，无分页。

### `GET /api/cards?q=`

`q` 参数传入查询表达式。为空时返回当前版本全部卡牌。

```
GET /api/cards?q=费用:>5&类型:法术&职业:法师
```

旧的 `search` 参数保留但标记 deprecated。同时传 `q` 和 `search` 时 `q` 优先生效。

### 模块划分

整个翻译链路无状态——不读文件、不查数据库、不依赖全局可变状态。

| 模块 | 职责 |
|------|------|
| `registry.py` | `build_registry(tag_def_path, set_def_path)` — 启动时读取 `tag_registry.toml` + `set_registry.toml`，构建不可变 `Registry`（含 `tag_lookup`、`enum_labels`、`race_tag_map`、`set_lookup`、`set_*_ids`、`card_fields`、`special_fields`、`fields`）。请求处理中只读不写 |
| `parser.py` | `parse(q, registry)` — 纯函数。tokenize → 字段解析（用 `registry.tag_lookup`）→ 枚举值翻译（用 `registry.enum_labels`）→ 系列名翻译（用 `registry.set_lookup`） |
| `sql_builder.py` | `build_where(ast, registry)` — 纯函数。AST → 参数化 SQL WHERE。合成字段展开查 `registry.race_tag_map` / `registry.set_*_ids` |

**每请求**：`parse()` + `build_where()`，纯函数调，同输入永远同输出。

### 测试策略

`Registry` 是纯数据——测试时直接构造，不需要 mock。覆盖三层：

1. **Tokenizer** — 特殊字符、引号、「」、空格、`&` 的分割正确性
2. **Parser** — 字段解析、值格式解析、非法输入的错误恢复（含枚举值翻译、系列名翻译）
3. **SQL builder** — 每种字段类型的 SQL 生成、参数化、JOIN 检测、合成字段展开

---

## 前端行为

### 自动补全

- 输入字段名片段 → 弹出匹配字段列表（名称 + 别名 + 类型标注）
- 输入 `字段名:` → 枚举字段弹出值列表，数值字段提示格式
- 数据来自 `GET /api/search/fields`

### Chip 模式

输入确认后条件拆解为可视化 chip：

- 同行 chip = AND（`&`），行间 = OR（空格）
- 点击 chip → 切换启用/禁用。禁用的 chip 不参与 API 请求
- 点击 × → 删除
- 输入框左侧数字 = 当前编辑目标行，左右箭头切换行，点击数字下拉选行

### URL 同步

搜索状态编码到 `?q=`，可分享、可书签、浏览器前进/后退。chip 变更 → 重序列化为 `q=` → URL 同步。禁用的 chip 不参与序列化。
