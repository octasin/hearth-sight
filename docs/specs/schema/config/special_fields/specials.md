# special_fields — 特殊字段详解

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
- **翻译**：`SELECT value, (label)."<locale>" FROM tag_enum WHERE enum_class='TAG_RACE' AND variant='s_raceNames' AND value = ANY($1) ORDER BY (SELECT sort_order FROM card_race WHERE race_id=value), value`——`sort_order = -1`（不在硬编码数组）非唯一，须二级键保证确定性（2026-07-14 判例）
- **enum_ref**：无（翻译路径引擎硬编码）

## bacon_race_pool — 酒馆·种族绑定

- **special 值**：`bacon_race_pool`
- **type**：`enum_set`
- **语义**：卡牌属于哪些酒馆种族池（每局 = 常驻 + 5 个种族池；绑定池在局才出现该卡）。
  无绑定 = 中立（常驻池）
- **计算规则**：BACON_SUBSET_* boolean tag（value > 0）经 `bacon_subset_race` 表归一为
  race_id，按 `card_race.sort_order` 游戏序排（融合怪 26 无 card_race 行 → 999 殿后）。
  subset tag 集合表驱动（`WHERE tag_id IN (SELECT subset_tag_id FROM bacon_subset_race)`），
  不硬编码——德莱尼式新种族上线自动生效
- **语义依据**：客户端 `GetRacesForTrinket()`（EntityBase.cs）即此路径——饰品种族
  从 subset tag 映射后按 SortRaceList 游戏序渲染
- **数据依赖**：`card_tag` 表 BACON_SUBSET_* / PG `bacon_subset_race` 表 /
  PG `card_race` 表 sort_order / PG `tag_enum` `TAG_RACE` `s_raceNamesBattlegrounds`
- **翻译**：`s_raceNamesBattlegrounds` variant（26=融合怪；`s_raceNames` 26=全部，
  酒馆语境不适用）
- **enum_ref**：无（表驱动，值域 = bacon_subset_race.race_id）

## banned_bacon_race_pool — 酒馆·禁用种族

- **special 值**：`banned_bacon_race_pool`
- **type**：`enum_set`
- **语义**：池子在局则该卡被禁用（与绑定为对偶关系：绑定=在局才出现，
  禁用=在局则不可用）。载体：英雄 / 畸变 / 奖励（v322 实测 ≈29 卡）
- **计算规则**：4 个槽位 tag（2703 / 3131 / 3132 / 3133，"禁用种族1-4"）的值
  即 TAG_RACE race_id，按 card_race.sort_order 游戏序排。槽位 tag id 进代码
  （无机械源，special 先例：race 硬编码 tag 200）——**游戏新增禁用种族5 槽位
  需扩 `_BANNED_RACE_TAG_IDS` 与排序分支的 IN 清单**
- **数据依赖**：`card_tag` 表 4 槽位 tag / PG `card_race` 表 / `tag_enum`
  `TAG_RACE` `s_raceNamesBattlegrounds`
- **翻译**：同上
- **enum_ref**：无

## keywords — 关键字

- **special 值**：`keyword`
- **type**：`id_set`
- **语义**：卡牌自身拥有该关键字机制。判定同 `has_tag`：`value > 0`（GetTag 真值表
  物化列，可 >1 仅排除 0；蕴含 `NOT is_reference OR is_power_keyword`——r=1∧pk=0 行
  value=0，见 card_tag 计算规则）
- **计算规则**：
  ```sql
  SELECT ct.tag_id FROM card_tag ct
  JOIN keyword_text kt ON ct.tag_id = kt.tag_id
  WHERE ct.dbf_id = <card> AND ct.value > 0 ORDER BY kt.sort_order
  ```
- **数据依赖**：`card_tag` 表（`value`）/ PG `keyword_text` 表
- **翻译**：`SELECT tag_id, (name)."<locale>", (text)."<locale>" FROM keyword_text WHERE tag_id = ANY($1)`
- **enum_ref**：无（翻译走 keyword_text 表）

## ref_keywords — 引用关键字

- **special 值**：`ref_keyword`
- **type**：`id_set`
- **语义**：卡牌效果文本中提及（引用）但自身不一定拥有的关键字
- **计算规则**：与 keyword 对称，判定同 `has_ref_tag`：`ref_value > 0`
  （ref_value = is_reference ? origin : NULL——纯引用行 value=0，必须读此列）
- **数据依赖**：同 keywords（读 `ref_value`）
- **翻译**：同 keywords
- **与 keyword 的关系**：r=1∧pk=1 行 value = ref_value = origin → 同时出现在两个 set 中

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
