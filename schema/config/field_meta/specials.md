# field_meta — special 字段详解

每个 special 字段的语义、计算规则、数据依赖、翻译路径。

## classes — 职业

- **special 值**：`class`
- **type**：`enum_set`
- **语义**：卡牌所属职业。多职业卡走 bitmask（tag 476），单职业卡走 tag 199
- **计算规则**：
  ```
  IF tag_476 > 0 THEN bitmask(476) 展开（TAG_CLASS / s_classNames）
  ELSE tag_199 的值
  ```
- **数据依赖**：`card_tag` 表 tag 476 + tag 199 / PG `tag_enum` 表 `TAG_CLASS` `s_classNames`
- **翻译**：`SELECT value, (label)."<locale>" FROM tag_enum WHERE enum_class='TAG_CLASS' AND variant='s_classNames' AND value = ANY($1)`
- **enum_ref**：`s_classNames`

## race — 种族

- **special 值**：`race`
- **type**：`id_set`
- **语义**：卡牌种族归属。主种族 tag 200 + 多种族标记 isRaceTags
- **计算规则**：tag 200 的值（>0 入 set）UNION card_race 中该卡 tag >= 1 的条目，按 `card_race.sort_order` 排序
- **数据依赖**：`card_tag` 表 tag 200 + isRaceTags / PG `card_race` 表 / PG `tag_enum` 表 `TAG_RACE` `s_raceNames`
- **翻译**：`SELECT value, (label)."<locale>" FROM tag_enum WHERE enum_class='TAG_RACE' AND variant='s_raceNames' AND value = ANY($1) ORDER BY (SELECT sort_order FROM card_race WHERE race_id=value)`
- **enum_ref**：无（翻译路径引擎硬编码）

## keywords — 关键字

- **special 值**：`keyword`
- **type**：`id_set`
- **语义**：卡牌自身拥有该关键字机制。筛选 `NOT is_reference OR is_power_keyword`
- **计算规则**：
  ```sql
  SELECT ct.tag_id FROM card_tag ct
  JOIN keyword_text kt ON ct.tag_id = kt.tag_id
  WHERE ct.dbf_id = <card> AND (ct.is_reference = FALSE OR ct.is_power_keyword = TRUE)
    AND ct.value >= 1 ORDER BY kt.sort_order
  ```
- **数据依赖**：`card_tag` 表（`is_reference` / `is_power_keyword` / `value`）/ PG `keyword_text` 表
- **翻译**：`SELECT tag_id, (name)."<locale>", (text)."<locale>" FROM keyword_text WHERE tag_id = ANY($1)`
- **enum_ref**：无（翻译走 keyword_text 表）

## ref_keywords — 引用关键字

- **special 值**：`ref_keyword`
- **type**：`id_set`
- **语义**：卡牌效果文本中提及（引用）但自身不一定拥有的关键字
- **计算规则**：与 keyword 对称，筛选 `is_reference = TRUE`
- **数据依赖**：同 keywords
- **翻译**：同 keywords
- **与 keyword 的关系**：`is_reference = TRUE` 且 `is_power_keyword = TRUE` → 同时出现在两个 set 中

## standard — 标准模式

- **special 值**：`standard`
- **type**：`boolean`
- **语义**：卡牌是否在当前标准模式可用
- **计算规则**：`card_raw.set_id` IN `is_standard = true` 的 set_id 集合（来自 PG `set_registry`）
- **数据依赖**：`card_raw` 表 / PG `set_registry` 表 `is_standard` 列
- **翻译**：无需翻译（boolean）

## wild — 狂野模式

- **special 值**：`wild`
- **type**：`boolean`
- **语义**：卡牌是否在狂野模式可用
- **计算规则**：`card_raw.set_id` IN `is_wild = true` 的 set_id 集合（来自 PG `set_registry`）
- **数据依赖**：同 standard
- **翻译**：无需翻译（boolean）
