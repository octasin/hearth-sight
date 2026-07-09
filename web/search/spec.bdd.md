# search — BDD 场景

> `«...»` 表示不参与断言的省略值。error 场景返回 400。

---

## 1. 基本语法

### Scenario: 单关键词全文搜索

- **Given** 卡牌 «A» 的 `card_locale.name`（zhCN）含"火球术"，卡牌 «B» 不含
- **When** 查询 `火球`
- **Then** `card_locale` zhCN+enUS name + `card_text` zhCN+enUS plain_text + `card_raw.guid` 做 ILIKE 子串匹配
- **And** 返回 «A»
- **And** 不返回 «B»

### Scenario: OR 搜索（空格分隔）

- **Given** «A» 名称含"火球"，«B» 名称含"寒冰"，«C» 名称含"烈焰"
- **When** 查询 `火球 寒冰`
- **Then** 返回 «A» 和 «B»
- **And** 不返回 «C»

### Scenario: AND 搜索（& 连接）

- **Given** «A» 名称含"火球"且 `card_tag` 有 tag_id=202 value=«法术_id»，«B» 名称含"火球"但 tag_id=202 value=«随从_id»
- **When** 查询 `火球&类型:法术`
- **Then** 返回 «A»
- **And** 不返回 «B`

### Scenario: NOT 搜索（仅在 `:` 后有效）

- **Given** «A» 的 `card_tag` tag_id=202 value=«法术_id»，«B» 同 tag value=«随从_id»
- **When** 查询 `类型:!法术`
- **Then** 返回 «B`
- **And** 不返回 «A»

### Scenario: 全文搜索中的 ! 是字面文本

- **Given** «A» 名称含"出发！"
- **When** 查询 `!出发`
- **Then** 全文搜索子串 `!出发`
- **And** 不做 NOT 语义

### Scenario: AND 优先级高于 OR

- **When** 查询 `火&类型:法术 寒冰`
- **Then** 等价于 `(火&类型:法术) 寒冰`
- **And** OR 组之间正确分离

### Scenario: 多个 & 串联

- **Given** «A» `card_tag` 中 tag_id=48（费用）value=5、tag_id=202（类型）=«法术_id»、tag_id=199（职业）=«法师_id»
- **When** 查询 `费用:>3&类型:法术&职业:法师`
- **Then** 三条 JOIN `card_tag` 分别过滤
- **And** 返回 «A»

---

## 2. 字段名解析

### Scenario: 中文字段名

- **When** 查询 `费用:3`
- **Then** 解析为 tag source，tag_id=48 → `card_tag` JOIN 过滤

### Scenario: 英文枚举名（不区分大小写）

- **When** 查询 `COST:3`
- **Then** 匹配到 tag_id=48

### Scenario: 全角冒号

- **When** 查询 `费用：3`
- **Then** 行为与 `费用:3` 完全相同

### Scenario: tag ID 前缀引用

- **When** 查询 `tag48:3`
- **Then** 解析为 tag_id=48

### Scenario: card_raw 列字段

- **When** 查询 `m_artistName:Alex`
- **Then** `card_raw.artist_name` ILIKE %Alex%（直接取列，无需 JOIN）

### Scenario: 字段别名

- **When** 查询 `艺术家:Alex`
- **Then** 等价于 `m_artistName:Alex`

### Scenario: set_id 字段

- **When** 查询 `set_id:18`
- **Then** `card_raw.set_id = 18`（直接取列，无需 JOIN）

### Scenario: is_standard 布尔字段

- **When** 查询 `is_standard:true`
- **Then** `card_raw.set_id` IN 标准模式系列 ID 集合

### Scenario: 冒号左边不是已知字段名 → 全文搜索

- **Given** "抉择"不在字段注册表中
- **When** 查询 `抉择：造成伤害`
- **Then** 整段 `抉择：造成伤害` 当作全文搜索值，不报错

---

## 3. 数值匹配

### Scenario: 精确等于

- **When** 查询 `费用:3`
- **Then** `card_tag WHERE tag_id=48 AND tag_value=3`

### Scenario: 大于 / 小于

- **When** 查询 `费用:>5`
- **Then** `card_tag WHERE tag_id=48 AND tag_value > 5`

### Scenario: 范围

- **When** 查询 `费用:1-3`
- **Then** `tag_value >= 1 AND tag_value <= 3`

### Scenario: 多值或

- **When** 查询 `费用:0|3|7`
- **Then** `tag_value IN (0, 3, 7)`

### Scenario: 组合范围

- **When** 查询 `费用:0|3-5|>7`
- **Then** `tag_value = 0 OR (tag_value >= 3 AND tag_value <= 5) OR tag_value > 7`

### Scenario: NOT 组合范围

- **When** 查询 `费用:!1-3`
- **Then** `NOT (tag_value >= 1 AND tag_value <= 3)`

---

## 4. 枚举匹配

### Scenario: 枚举精确匹配

- **Given** tag 199 枚举值 `«法师_id»` 标签="法师"
- **When** 查询 `职业:法师`
- **Then** `card_tag WHERE tag_id=199 AND tag_value=«法师_id»`

### Scenario: 枚举 NOT

- **When** 查询 `类型:!英雄`
- **Then** `card_tag` 排除 tag_value=«英雄_id»

### Scenario: 枚举值不在已知标签中 → 降级子串

- **Given** `«未知值»` 不是已知枚举标签
- **When** 查询 `职业:«未知值»`
- **Then** 降级为子串匹配，不报错

### Scenario: 合成字段 — 职业（bitmask 展开）

- **Given** «A» `card_tag` 无 tag 199，但 tag 476 = «bitmask_含法师»
- **When** 查询 `职业:法师`
- **Then** 返回 «A`（多职业卡通过 bitmask 命中）
- **And** SQL 含 `(tag199 = «法师_id») OR ((tag476 >> («法师_id» - 1)) & 1 = 1)`

### Scenario: 合成字段 — 职业中立排除多职业

- **Given** «A» `card_tag` tag 199 = «中立_id» 且无 tag 476，«B» tag 199 = «中立_id» 且 tag 476 > 0
- **When** 查询 `职业:中立`
- **Then** 返回 «A`
- **And** 不返回 «B`

### Scenario: 合成字段 — 种族（bool_tags 展开）

- **Given** «A» `card_tag` tag 200 = «野兽_id»，«B» tag 200 = «野兽_id» 且 tag«野猪人_tag» = 1
- **When** 查询 `种族:野猪人`
- **Then** 返回 «B`
- **And** SQL 含 `(tag200 = «野猪人_id») OR (tag«野猪人_tag» = 1)`

---

## 5. 布尔匹配

### Scenario: true / false

- **When** 查询 `可收藏:true`
- **Then** `card_tag WHERE tag_id=321 AND tag_value=1`

### Scenario: NOT boolean

- **When** 查询 `可收藏:!true`
- **Then** 等价于 `tag_value != 1 或 IS NULL`

---

## 6. 字符串匹配

### Scenario: 子串匹配（默认）

- **When** 查询 `名称:火`
- **Then** `card_locale.name ILIKE %火%`（zhCN + enUS）

### Scenario: 精确匹配

- **When** 查询 `名称:=火球术`
- **Then** `card_locale.name = '火球术'`（zhCN + enUS）

### Scenario: 前缀匹配

- **When** 查询 `名称:^炎`
- **Then** `card_locale.name ILIKE '炎%'`

### Scenario: 正则匹配

- **When** 查询 `描述:/\\$\\d+/`
- **Then** `card_text.plain_text ~ '\$\d+'`（zhCN + enUS）

---

## 7. 引号与转义

### Scenario: 双引号包裹含空格的搜索值

- **When** 查询 `描述:"造成 6 点伤害"`
- **Then** 搜索完整短语，空格不参与 OR 解析

### Scenario: 「」字段作用域 — OR 分发

- **Given** «A» 职业=法师，«B» 职业=牧师，«C» 职业=战士
- **When** 查询 `职业:「法师 牧师」`
- **Then** 等价于 `职业:法师 职业:牧师`
- **And** 返回 «A» 和 «B`

### Scenario: 「」字段作用域 — AND

- **Given** «A» 的 `card_tag` 中 tag_id=199 同时有 value=«法师_id» 和 value=«牧师_id»
- **When** 查询 `职业:「法师&牧师」`
- **Then** 等价于 `职业:法师&职业:牧师`
- **And** 返回 «A»

### Scenario: 反斜杠转义特殊字符

- **When** 查询 `5\&3`
- **Then** 全文搜索字面文本"5&3"

### Scenario: 包含 `:` 的文本搜索（未知字段名不触发分隔）

- **Given** "战吼"不在字段注册表中
- **When** 查询 `战吼：造成伤害`
- **Then** 全文搜索 `战吼：造成伤害`

---

## 8. 纯数字搜索

### Scenario: 纯数字触发 dbf_id 精确匹配

- **When** 查询 `«dbf_id»`
- **Then** `card_raw.dbf_id = «dbf_id»`（精确匹配）
- **And** 同时走全文搜索（`card_locale` + `card_text` ILIKE + `card_raw.guid` ILIKE）

### Scenario: 非纯数字不触发 dbf_id 匹配

- **When** 查询 `火123球`
- **Then** 仅走全文搜索

---

## 9. NULL 与边界

### Scenario: 空查询

- **When** `q` 为空或未传
- **Then** 返回当前版本全部卡牌

### Scenario: tag 不存在

- **When** 查询 `费用:null`
- **Then** `NOT EXISTS (SELECT 1 FROM card_tag WHERE tag_id=48 AND dbf_id=cr.dbf_id AND version_id=cr.version_id)`

### Scenario: = n OR tag 不存在

- **When** 查询 `费用:0?`
- **Then** `(tag_value = 0 OR NOT EXISTS ...)`

### Scenario: 非 0 默认值

- **When** 查询 `费用:100?`
- **Then** `(tag_value = 100 OR NOT EXISTS ...)`

---

## 10. 错误处理

### Scenario: NOT 后无值

- **When** 查询 `费用:!`
- **Then** 该条件无效果，丢弃（API 照常返回 200，无结果）

### Scenario: `&` 后无值

- **When** 查询 `火球&`
- **Then** `&` 丢弃并附 warning，`火球` 全文搜索照常

### Scenario: 数值操作符后无值

- **When** 查询 `费用:>`
- **Then** 该条件无效果，丢弃

### Scenario: 正则语法错误

- **When** 查询 `描述:/[unclosed/`
- **Then** 该条件无效果，丢弃（不报 400）

---

## 11. 按需 JOIN

### Scenario: 仅 set / special / dbfid 字段 → 不 JOIN card_tag

- **When** 查询 `set_id:18&dbfid:12345`
- **Then** SQL 只查 `card_raw`，不 JOIN `card_tag` / `card_locale` / `card_text`

### Scenario: tag 字段 → JOIN card_tag

- **When** 查询 `费用:>5&攻击力:>3`
- **Then** SQL JOIN `card_tag` 两次（分别 tag_id=48 和 tag_id=47）

### Scenario: card_locale 字段 → JOIN card_locale

- **When** 查询 `名称:火球`
- **Then** SQL JOIN `card_locale` zhCN + enUS

### Scenario: 全文搜索 → JOIN card_locale + card_text

- **When** 查询 `火球`
- **Then** SQL JOIN `card_locale` zhCN+enUS 和 `card_text` zhCN+enUS
