# search — 卡牌搜索

单文本输入框完成复杂的卡牌筛选。空格=OR，`&`=AND，`:` 限定字段，`!` 取反，`「」` 字段作用域。简单搜索（`火球`）直接工作；高级语法按需发现。

## 架构

前端只做 `&` / 空格切割 + `""` 和 `「」` 边界保护，产出 `string[][]`。后端负责分类、字段验证、值解析、SQL 生成、查库。

两条 API，各司其职：

| 端点 | 职责 | 输入 | 输出 |
|------|------|------|------|
| `POST /api/search/parse` | 解析验证 | `or_groups` + `order_by` | diagnostics + rejected_at + order_warnings |
| `POST /api/cards/search` | 搜索 + 排序查库 | `or_groups` + `order_by` + `view` + offset/limit | `{cards \| table, total}` |

```
输入框 → splitByTopLevel() → 前端 chip 渲染
    │
    ├─ 搜索按钮 → POST /api/search/parse → chip 标红
    │
    └─ parse 无误 → 构造结构化参数 → GET /api/cards → CardGrid 渲染
```

`/api/search/parse` 不查数据库、不返回卡牌。`/api/cards` 不关心用户输入文本怎么来的，只收已解析好的结构化条件。两者独立推进。

### 模块划分

```
search/
├── parser.py       # 纯函数：string[][] → 分类 + 字段验证 + 值解析
│                   #   parse_order_by() — 排序字段验证（共用左值查找链）
├── sql_builder.py  # 纯函数：结构化条件 → 参数化 SQL
│                   #   build_order_by() — 排序字段 → ORDER BY 表达式 + LEFT JOIN
└── number_value.py # 纯函数：数值字符串 → (op, params)

server/infra/       # 左值字段注册表（TomlStore 单例，Live 查询，无快照）
├── tag_registry.py           # tag 字段（费用、tag199、…）
├── card_asset_registry.py    # card_asset_data 列（名称、dbf_id、…）
├── composite_registry.py     # 合成字段（酒馆·时空扭曲·类型）
└── special_field_registry.py # set 字段 + card_text 字段（系列、描述、…）
```

infra 层只回答"名字 → type + 定位信息"，search 层回答"结构化条件 → SQL"。两层不混。

## 相关 spec

| 文件 | 内容 |
|------|------|
| `condition.md` | parser/sql_builder 接口协议 — Condition 数据结构 |
| `sql_builder.md` | 结构化条件 → 参数化 SQL 规则 |
| `spec.old.md` | 旧版 spec（归档参考） |

---

## API 协议

### `POST /api/search/parse`

```json
// Request — 每个 unit 带 enabled 状态；灰掉的 chip 也发送，参与验证但不参与 cards 查询
{
  "or_groups": [
    [{"text": "费用:>5", "enabled": true}, {"text": "类型:法术", "enabled": false}],
    [{"text": "火球", "enabled": true}]
  ]
}

// Response — 解析成功，无条件错误
{"applied": 3, "rejected": 0, "warnings": [], "rejected_at": {}}

// Response — 有条件被拒绝
{"applied": 2, "rejected": 1, "warnings": [{"group_idx": 0, "unit_idx": 1, "reason": "未闭合的「"}], "rejected_at": {"0,1": true}}
```

- parse 验证全部 unit（含 `enabled: false`），前端从自己的 request 数据知道哪个 unit 是灰的
- `rejected_at` 的 key 是 `"gi,ui"` 格式（group index, unit index）。前端用已有 chip 位置直接标红，不依赖后端返回 groups 结构
- cards 查询只使用 `enabled: true` 的 unit

#### Order by

排序与筛选完全独立——不混在 `or_groups` 的 AND/OR 语法里，走独立字段 `order_by`。无冒号语法：输入只写左值名，方向由 chip UI 切换。

```json
// Request — 新增 order_by 字段
{
  "or_groups": [
    [{"text": "费用:>5", "enabled": true}]
  ],
  "order_by": [
    {"text": "dbf_id", "desc": false, "enabled": true},
    {"text": "费用", "desc": true, "enabled": false}
  ]
}

// Response — 新增 order_warnings 字段
{
  "applied": 1, "rejected": 0, "warnings": [],
  "rejected_at": {},
  "order_warnings": [
    {"index": 1, "text": "费用", "reason": "..."}
  ]
}
```

- `text` 是原始输入的左值名，由后端走查找链验证
- `desc`: false=ASC, true=DESC。前端 chip 点击切换，默认 ASC
- `enabled: false` 的条目在后端解析时跳过
- `order_warnings` 返回字段不存在或类型不支持排序的条目
- 多列排序：chip 从左到右 = ORDER BY 从左到右
- 无 order_by 时默认 `ORDER BY cr.m_id`
- 排序不自动查询——修改 order 后需点击搜索才生效

### 搜索框前缀补全（2026-08-04）

**终决放弃 contenteditable chip 化**，采用纯 `input` + 下拉补全面板：
字段名补全（左值，标注来源与类型）+ 右值 label 前缀补全。键盘导航
（↑↓ 选择、Tab/Enter 补全）。

### 排序唯一性与分页保序（2026-08-02 终案，不变式）

- **排序键必须唯一**：非唯一排序键在 LIMIT/OFFSET 分页下跨页顺序不稳定
  （漏卡/重卡）。`build_order_by` 末尾**永久追加 `cr.m_id ASC` 作
  tiebreaker**（已含则去重跳过）——TOML 侧 `order_by` 无需显式 dbf_id，
  后端自动补；前端 dbf_id chip 始终存在、不可删、方向固定 ASC
- **表格两步查询保序**：第一步 ID 查询带 ORDER BY + extra JOINs；第二步
  `= ANY(array)` 不保序，Python 侧按第一步返回的 `dbf_ids` 原始顺序重排

### `GET /api/cards`

结构化参数 + 分页。具体参数格式待定（取决于 SQL builder 的产出结构）。

```json
// Response
{"cards": [...], "total": 247}
```

`cards` 元素字段由搜索结果卡片单元格的需求驱动——至少包含 `dbf_id`、`name`，可能加上费用/类型/职业/稀有度用于 badge 渲染。最终字段集待定。

---

## 查询语法

### 基本结构

```
query       = or_group *(SP or_group)
or_group    = and_unit *("&" and_unit)
and_unit    = field_unit / text_unit
field_unit  = [hop_chain] field_name (":" / "：") ["!"] value
            / [hop_chain] field_name (":" / "：") ["!"] "「" or_group "」"
hop_chain   = hop_step "->" [hop_chain]
hop_step    = ["^" / "＾"] tag_name
text_unit   = value
```

| 运算符 | 语义 | 示例 |
|--------|------|------|
| 空格 | OR | `火球 寒冰` → 名称含火球或寒冰 |
| `&` | AND（优先级高于空格） | `火球&法术` → 名称同时含火球和法术 |
| `:` / `：` | 字段限定 | `费用:5` → cost = 5 |
| `!` / `！` | NOT（仅用于 `:` 后值前） | `类型:!法术` → 类型不为法术 |
| `「」` | 字段作用域 | `职业:「法师 牧师」` → 职业:法师 OR 职业:牧师 |
| `->` | 跳转链（复合左值前缀，2026-08-25 收口） | `英雄技能->费用:2` → 当前卡的英雄技能指向的卡，费用=2 |
| `^` / `＾` | 反向跳转（贴边名前缀） | `^英雄技能->费用:2` → 被`英雄技能`tag 指向当前卡的那些卡，费用=2 |

- `!` 在无字段限定时永远是字面标点，不当 NOT 解析
- 冒号仅在前缀匹配已知字段名时才当分隔符——否则整段降级为全文搜索
- `「」` 仅出现在字段名后、冒号后右值的最外层，不嵌套。内部 `「」` 视语法非法

### 引号与转义

- `"..."` / `"..."` / `"..."` / `"..."` — 字面文本。内部空格、`&`、`:`、`|`、`->` 失去语法含义
- `「」` — 字段作用域。内部保留完整语法，所有条件共享冒号前的字段名
- `\` — 转义紧跟的一个字符

### 错误恢复

解析器不因非法输入崩溃。无法解析的单元被丢弃并在响应中附带警告，合法部分照常执行：

| 情况 | 行为 |
|------|------|
| 未闭合的引号 / 「」 | 丢弃该 unit |
| `&` 在头尾 | 丢弃孤立的 `&` 及关联 unit |
| 冒号后无值 | 该字段限定不生效 |
| 数值/正则格式非法 | 丢弃该 unit |
| 跳转链边非法（未知 tag / 非 card_id 型）或右侧非 `字段:值` 形态 | 丢弃该 unit，warning 带具体原因 |

---

## 左值解析

### Lookup 顺序

```
输入字符串（大小写不敏感）
  → 1. tag_registry          → 命中 → tag_id + type
  → 2. card_asset_registry   → 命中 → field_name + type
  → 3. composite_registry    → 命中 → label + type + sources
  → 4. special_field_registry → 命中 → field_key + type
  → 都没命中 → unknown → warning，该 unit 标记 rejected
```

每步命中后不再继续。每个 registry 是 TomlStore 单例，parser 每次请求实时查询，不使用预建快照或中间对象。

### 1. tag_registry

来自 `config/tag_registry.toml`。可匹配 `tags.<id>.name` 和 `tags.<id>.aliases`。同时自动注册 `tag{id}` 形式指向 `source="tag_raw"`——跳过枚举翻译和合成展开，始终走数值比较。

| tag_registry type | 搜索 type | RHS 解析 |
|-------------------|----------|---------|
| `scalar` | `number` | 数值比较 |
| `bool` | `boolean` | true/false |
| `enum` | `enum` | 枚举标签匹配 |
| `bitfield` | `bitfield` | bit 位检测 |
| `card_id` / `deck_id` / `subset_id` / `tag_id` | `number` | 数值比较 |
| `unknown` | `number` | 数值比较 |

### 2. card_asset_registry

来自 `config/card_asset_registry.toml`。可匹配 `fields.<field_name>.name` 和 `fields.<field_name>.aliases`。同时 `field_name` 本身（如 `m_ID`、`m_textInHand`）自动作为裸列名注册——直接映射到 `card_asset_data.<field_name.lower()>`，跳过 name/aliases 翻译。

| asset type | 搜索 type | RHS 解析 |
|-----------|----------|---------|
| `locale_string` | `locale_string` | 字符串匹配，默认跨 zhCN+enUS |
| `string` | `string` | 字符串匹配 |
| `number` | `number` | 数值比较 |

### 3. composite_registry

来自 `config/composites.toml`。独立字段源——定义由多个底层 tag 组成的合成字段。命中后返回 `label` + `type` + `sources` 列表，SQL builder 按 sources 展开为多条条件。

```toml
[[fields]]
label = "酒馆·时空扭曲·类型"
type = "label_set"
sources = [
    { source = "tag", id = 4466, name = "小型" },
    { source = "tag", id = 4467, name = "大型" },
]
```

（`酒馆·种族绑定` / `酒馆·禁用种族` 原为 composite，2026-08-25 迁 special——
种族池语义（race_id 归一 + card_race.sort_order 游戏序）超出 composite sources
描述能力，见 specials.md bacon_race_pool / banned_bacon_race_pool 节。）

| composite type | 搜索 type | RHS 解析 |
|---------------|----------|---------|
| `enum_set` | `enum_set` | 枚举标签匹配，按 sources 取并集 |
| `label_set` | `label_set` | 标签名匹配，按 sources 取并集 |

### 4. special_field_registry

来自 `config/special_fields.toml`。兜底注册——需要单独代码处理、无法用简单 tag 查表或 composite sources 描述的字段。

搜索层按下表消费：

| field_key | 搜索 type | 计算方式 |
|-----------|----------|---------|
| `classes` | `enum_set` | tag 199 (enum) + tag 476 (bitmask 展开) + 中立排除 |
| `race` | `enum_set` | tag 200 (enum) + race 布尔 tag 展开 |
| `keywords` | `enum_set` | tag is_power_keyword |
| `ref_keywords` | `enum_set` | tag is_reference |
| `set` | `enum_set` | set_registry 表查询 |
| `standard` | `boolean` | set_id IN standard_set_ids |
| `wild` | `boolean` | set_id IN wild_set_ids |
| `plain_text` | `locale_string` | 渲染后描述文本（`card_text.plain_text`），别名 `描述`、`text` |
| `bacon_race_pool` | `enum_set` | BACON_SUBSET_* tag 经 bacon_subset_race 表归一为 race_id；`中立`=无绑定 tag |
| `banned_bacon_race_pool` | `enum_set` | 4 个槽位 tag（2703/3131-3133）值即 race_id |

### locale 下标

`locale_string` 类型字段支持 `.locale` 后缀指定单一 locale：`名称.enUS`、`text.thth`。默认（无后缀）跨 zhCN + enUS 双 locale 匹配。

locale 代码大小写不敏感，但必须匹配 PG `locale_text` 复合类型中的有效 locale 名。

### 跳转（hop）

跳转链是 field_unit 的**左值前缀**（2026-08-25 收口，本意模型）：

```
[^]边->[^]边->…->字段:值
```

- 边（hop_step）：card_id 型 tag 名（不走字段查找链），`^` / `＾` 前缀 = 反跳
  （查哪些卡的该 tag 值指向当前卡），缺省正跳（沿 tag 值指向的卡）
- 终端字段：走上方完整 lookup 链（tag / card_asset / composite / special）
- 多段链从左到右 = 从当前卡出发的遍历序；最左段边最贴近当前卡
- 同一目标卡多条件：写多条同链 unit。**仅正跳等价**——card_tag 主键
  (version_id, dbf_id, tag_id) 保证当前卡的同一 tag 只有一行一值，多个
  EXISTS 必然指向同一张目标卡；**反跳不等价**——引用者天然一对多（如
  229 稳固射击被 160 张卡引用），两条反跳 unit 是独立 EXISTS，可绑定
  **不同**引用者。"同一引用者多条件"（如 引用我且类型:英雄且费用:2）
  当前语法表达不了，为已知限制
- 箭头右侧必须是 `字段:值` 形态；fulltext 终端、嵌套单元、非 card_id 边
  显式拒绝（warning 带原因）
- 复合字段作为跳转边（如 `法术派系->…`）仍待定，不在本模型内

---

## 右值解析

按左值 lookup 确定的搜索 type 分派：

### number

适用于 `number`（tag scalar/card_id/deck_id/…、card_asset number）。

`!` 前缀标记取反，`|` 合并离散值（含 null），`~` 表示范围，`<` / `>` / `<=` / `>=` 表示比较。

| 格式 | 示例 | 含义 |
|------|------|------|
| `n` | `费用:3` | = n |
| `!n` | `费用:!3` | != n |
| `n\|m\|...` | `费用:0\|3\|7` | IN (n, m, …) |
| `!n\|m\|...` | `费用:!0\|3\|7` | NOT IN (n, m, …) |
| `>n` / `>=n` | `费用:>5` | > / ≥ n |
| `!>n` / `!>=n` | `费用:!>5` | ≤ / < n（数学等价） |
| `<n` / `<=n` | `费用:<3` | < / ≤ n |
| `!<n` / `!<=n` | `费用:!<3` | ≥ / > n（数学等价） |
| `n~m` | `费用:1~3` | BETWEEN n AND m |
| `!n~m` | `费用:!1~3` | NOT BETWEEN n AND m |
| `null` | `费用:null` | tag 不存在 |
| `!null` | `费用:!null` | tag 存在 |
| `n\|null` | `费用:0\|null` | = 0 OR tag 不存在 |

### label

适用于 `enum`、`bitfield`、`enum_set`、`label_set`。四者 RHS 语法相同，仅 SQL builder 计算方式不同。

```
[!]标签名[|标签名...]
```

- `!` 作用在整个 `|` 合并的标签组上（`negated: true`），不逐个修饰
- `|` 是语法糖，合并标签名到同一 atom 的 `labels` 数组
- 标签名不区分大小写，与枚举值精确匹配
- 标签名 → 数值的翻译由 SQL builder 负责（查各自 registry 的枚举映射）

```
稀有度:传说
类型:!英雄
法术派系:火焰|冰霜
职业:「！牧师 ！法师&！战士」
```

### boolean

适用于 `boolean`（tag bool、special boolean）。

| 格式 | 含义 |
|------|------|
| `true` / `1` | 为真 |
| `false` / `0` | 为假 |

### string

适用于 `string`、`locale_string`。两者右值解析相同，差异在 SQL builder。

```
["!"] [=] value
["!"] "/" regex "/"
```

`!` 前缀标记取反。无 `|` 合并——每个 atom 一个值。`=` 前缀标记精确匹配，缺省为子串匹配。

| 格式 | 示例 | 含义 |
|------|------|------|
| `substring` | `描述:战吼` | ILIKE %战吼% |
| `!substring` | `描述:!战吼` | NOT ILIKE %战吼% |
| `exact` | `名称:=火球术` | = |
| `!exact` | `名称:!=火球术` | != |
| `regex` | `描述:/\$\\d+/` | ~ |
| `!regex` | `描述:!/\$\\d+/` | !~ |

### 全文搜索（无字段限定）

同时搜索名称（zhCN+enUS）、描述文本（plain_text zhCN+enUS）、GUID。纯数字输入额外触发 dbf_id 精确匹配。

---

## SQL 翻译

结构化条件 → 参数化 SQL。详见 `sql_builder.md`。所有用户值通过 psycopg2 `%(name)s` 绑定。base table 为 `card_asset_data cr`，tag 条件走 EXISTS 子查询。

---

## 排序

排序与筛选共用同一个左值查找链（tag → card_asset → composite → special），但过滤条件走 EXISTS、排序走 LEFT JOIN——拿到值才能 ORDER BY。

### 协议

排序与筛选完全独立——`order_by` 是 API 的独立字段，不混入 `or_groups`。输入只写左值名（`费用`、`dbf_id`），无冒号语法。方向由前端 chip 切换。

### 类型支持

| 类型 | 排序方式 | 排序列 |
|------|---------|--------|
| `card_asset.number` / `card_asset.string` | 直读列 | `cr.{column}` |
| `card_asset.locale_string` | zhCN 字典序 | `(cr.{column})."zhCN"` |
| `tag.number` / `tag_raw.number` | LEFT JOIN card_tag | `{alias}.value` |
| `tag.enum` | LEFT JOIN card_tag，按枚举值排序 | `{alias}.value` |
| `tag.boolean` | LEFT JOIN card_tag，0/1 排序 | `{alias}.value` |
| `special.plain_text` | LEFT JOIN card_text，zhCN 字典序 | `(ct.plain_text ->> 'zhCN')` |
| `special.set` | LEFT JOIN card_set + set_registry | `release_order, set_id` |
| `special.race` | LEFT JOIN card_tag(tag 200) + card_race | `sort_order, race_id` |
| `composite.label` | LEFT JOIN sources 各 tag | CONCAT_WS 文本字典序（聚类用） |
| `special.bacon_race_pool` | LATERAL card_tag×bacon_subset_race×card_race | sort_order 数组（游戏序），中立=空数组最前 |
| `special.banned_bacon_race_pool` | LATERAL card_tag×card_race | sort_order 数组（游戏序），无禁用=空数组最前 |

复合排序：`special.set` 在内部分两层——`release_order` 主排 + `set_id` 分簇，确保同系列卡牌不会穿插散开。`special.race` 同理 `sort_order` + `race_id`。

### 不支持的类型

多值字段（enum_set、label_set、keywords）和布尔字段（standard、wild）排序无意义——解析时拒绝并返回 warning：

| 类型 | 拒绝原因 |
|------|---------|
| `tag.bitfield` | 位掩码值无排序意义 |
| `special.classes` | 多值字段 |
| `special.keywords` / `special.ref_keywords` | 多值字段 |
| `special.standard` / `special.wild` | 布尔字段，排序无意义 |

### SQL 生成

所有排序表达式附带 `NULLS LAST`——缺失值排在末尾。JOIN 用 LEFT JOIN（不影响行数），与 WHERE 的 EXISTS JOIN 不冲突。同字段重复添加自动去重不会产重复 JOIN 别名。

默认排序：`ORDER BY cr.m_id`（无 order_by 时）。

### 前端交互

- 搜索栏右下 `+` 按钮 → 弹出输入框 → 输入字段名回车 → 生成 order chip
- chip 排列：`[最先写] [第二个] [+]`，从左到右 = ORDER BY 优先级
- 点击 chip 切换 asc/desc（↑ / ↓ 视觉区分）
- `×` 删除，拖拽调顺序
- 修改 order 不自动搜索，点搜索才生效
- 后端返回的 `order_warnings` 在筛选 chip 面板底部展示

---

## 前端行为

### Chip 模式

- 同行 chip = AND（`&`），行间 = OR（空格）
- 点击 chip → 切换启用/禁用。禁用的 chip 不参与 API 请求
- 点击 × → 删除
- 后端返回的 `rejected_at` 用于标红错误 chip
- 前端持有 `_lastGroups`（原始 `string[][]`），自己渲染 chip，不依赖后端返回 groups 结构

### 两条 API 调用时序

1. 用户输入 → `splitByTopLevel()` → 前端渲染 chip（纯本地）
2. 用户点搜索 → `POST /api/search/parse` → chip 标红 + warnings 展示
3. parse 无误 → 构造结构化参数 → `GET /api/cards` → CardGrid 渲染

### CardGrid 对接

CardGrid 是数据无关的瀑布流组件。合同：`opts.fetch(offset, pageSize)` → `{cards: [], total: N}`。搜索条件由闭包捕获传入，不经过 CardGrid。

### URL 同步

搜索状态编码到 `?q=`，可分享、可书签、浏览器前进/后退。chip 变更 → 重序列化 → URL 同步。禁用的 chip 不参与序列化。
