# tag_registry — BDD 验收场景

## 版本检测

### 首次运行 — 无已有 tag_registry.toml

- **Given** `config/tag_registry.toml` 不存在，PG `version` 表有记录 `version_name = «V1»`, `core_hash = «H1»`
- **When** 运行管道
- **Then** 所有 tag `type = "unknown"`、`status = "new"`、`first_seen_version = «V1»`
- **And** `metadata.version = «V1»`、`metadata.core_hash = «H1»`
- **And** 不执行值校验、不执行退役判定

### 版本未变 — 跳过

- **Given** `config/tag_registry.toml` 存在且 `metadata.version = «V1»`、`metadata.core_hash = «H1»`
- **And** PG `version` 表最新记录为 `version_name = «V1»`, `core_hash = «H1»`
- **When** 运行管道
- **Then** 跳过退出，不修改任何文件

### 版本变更 — 重新处理

- **Given** `config/tag_registry.toml` 存在且 `metadata.version = «V1»`
- **And** PG `version` 表最新记录为 `version_name = «V2»`, `core_hash = «H2»`
- **When** 运行管道
- **Then** 正常执行全部步骤

### Hotfix — version_name 相同但 core_hash 不同

- **Given** `config/tag_registry.toml` 存在且 `metadata.version = «V1»`、`metadata.core_hash = «H1»`
- **And** PG `version` 表最新记录为 `version_name = «V1»`, `core_hash = «H2»`
- **When** 运行管道
- **Then** 正常执行全部步骤（不跳过）

### 版本表为空 → fatal

- **Given** PG `version` 表无记录
- **When** 运行管道
- **Then** fatal 退出

---

## 错误处理

### fatal 退出（通用）

- **Given** 管道执行过程中遇到以下任一条件：PG `version` 表无记录 / `card_tag` 表无数据 / `dbf.unity3d` 不存在 / `Assembly-CSharp.dll` 不存在 / `enum_extractor` 执行失败（退出码≠0） / PG 连接失败
- **When** 管道在某一步检测到该条件
- **Then** log fatal，立即退出，退出码非零

### CARD_RACE asset 缺失 — 跳过 Step 5

- **Given** `dbf.unity3d` 中无 `CARD_RACE.asset`
- **When** 执行 Step 5
- **Then** log error，跳过 Step 5，所有 tag 不设置 `race_id`
- **And** 管道继续执行后续步骤

### KEYWORD_TEXT asset 缺失 — 跳过 Step 6

- **Given** `dbf.unity3d` 中无 `KEYWORD_TEXT.asset`
- **When** 执行 Step 6
- **Then** log error，跳过 Step 6，所有 tag 不设置 `is_keyword` 和 `keyword_text`
- **And** 管道继续执行后续步骤

### GameStrings.cs 缺失或不可解析

- **Given** `GameStrings.cs` 文件不存在或内容无法解析
- **When** 执行 Step 4
- **Then** log error，8 个 metadata key 的 `GLOBAL_KEY` 映射步骤全部回退为按 `GLOBAL_<PREFIX>_<ENUM_NAME>` 规律构造
- **And** 管道继续执行后续步骤

### GLOBAL.txt 缺失

- **Given** `strings.load("zhCN", "GLOBAL")` 因文件不存在返回空 dict
- **When** 执行 Step 4 和 Step 6
- **Then** 所有中文标签兜底为 `enum_name`（Step 4）或 `m_name` 原值（Step 6）
- **And** 管道继续执行后续步骤

### 单个 metadata Map 解析失败 — 跳过该 key

- **Given** `GameStrings.cs` 中 `s_classNames` Map 解析失败
- **And** 其余 7 个 Map 解析正常
- **When** 执行 Step 4
- **Then** log error，`[metadata.class]` 的中文标签全部用 `enum_name` 兜底
- **And** 其余 7 个 metadata key 正常提取中文标签
- **And** 管道继续执行后续步骤

---

## Step 3：GAME_TAG → tag 骨架

### 新 tag 从 GAME_TAG 发现

- **Given** 首次运行
- **And** `enum_extractor` 返回 `{«100»: "TAG_NEW"}`
- **When** 执行 Step 3
- **Then** 创建 `[tags.«100»]`：`game_tag_name = "TAG_NEW"`、`type = "unknown"`、`status = "new"`、`first_seen_version = «V1»`

### 已有 tag 更新枚举名

- **Given** 上轮 `[tags.«100»]` 有 `game_tag_name = "TAG_OLD_NAME"`
- **And** `enum_extractor` 返回 `{«100»: "TAG_NEW_NAME"}`
- **When** 执行 Step 3
- **Then** `game_tag_name` 更新为 `"TAG_NEW_NAME"`，其余人工字段保留原值

### 退役 tag 重新出现 → review

- **Given** 上轮 `[tags.«100»]` 有 `status = "retired"`
- **And** `enum_extractor` 返回包含 tag ID `«100»`
- **When** 执行 Step 3
- **Then** `status = "review"`、`review_reason = "已退役 tag 重新出现"`

---

## Step 4：元数据提取

### 8 个 metadata key 正常提取

- **Given** 首次运行
- **When** 执行 Step 4
- **Then** `[metadata.class]`、`[metadata.minion_type]`、`[metadata.rarity]`、`[metadata.card_type]`、`[metadata.spell_school]`、`[metadata.premium]`、`[metadata.role]`、`[metadata.mercenary_faction]` 均包含键值对

### GLOBAL.txt 查不到 → enum_name 兜底

- **Given** `enum_extractor` 返回 `TAG_CLASS` 包含 `{«15»: "MONK"}`
- **And** `strings.load("zhCN", "GLOBAL")` 中无 `GLOBAL_CLASS_MONK` 条目
- **When** 执行 Step 4
- **Then** `[metadata.class]` 中 `«15» = "MONK"`（用枚举名兜底）

### 首次运行 — fallback 全抄 values

- **Given** 首次运行
- **When** 执行 Step 4
- **Then** `[metadata.class.fallback]` 内容与 `[metadata.class]` 完全一致

### fallback 层 — 值被删除后追加

- **Given** 上轮 `[metadata.class]` 有 `«13» = "WHIZBANG"`，`[metadata.class.fallback]` 也有 `«13» = "WHIZBANG"`
- **And** 本轮 `enum_extractor` 返回 `TAG_CLASS` 不含值 `«13»`
- **When** 执行 Step 4
- **Then** `[metadata.class]` 中无 `«13»`，`[metadata.class.fallback]` 中 `«13» = "WHIZBANG"` 保留

### fallback 层 — 值恢复后 fallback 不删除

- **Given** 上轮 `[metadata.class.fallback]` 有 `«13» = "WHIZBANG"`（values 中已被删）
- **And** 本轮 `enum_extractor` 返回 `TAG_CLASS` 包含 `{«13»: "奇才"}`
- **When** 执行 Step 4
- **Then** `[metadata.class]` 中 `«13» = "奇才"`，`[metadata.class.fallback]` 中 `«13» = "WHIZBANG"` 仍保留

### fallback 层 — 管道不覆盖已有条目

- **Given** 上轮 `[metadata.class.fallback]` 有 `«13» = "自定义名"`（人手动改过）
- **And** 本轮 `enum_extractor` 返回 `TAG_CLASS` 不含值 `«13»`
- **When** 执行 Step 4
- **Then** `[metadata.class.fallback]` 中 `«13»` 保持 `"自定义名"`，不被追加逻辑覆盖

---

## Step 5：CARD_RACE → race_id

### 匹配已有 tag — type 未标注

- **Given** `CARD_RACE.asset` 有记录 `m_ID = «20»`, `m_isRaceTagId = «2524»`
- **And** `[tags.«2524»]` 已存在，`type = "unknown"`
- **When** 执行 Step 5
- **Then** `race_id = «20»`、`name = «metadata.minion_type[20] 的中文»`、`type = "bool"`、`bool_kind = "undecided"`

### 匹配已有 tag — type 已有标注

- **Given** `CARD_RACE.asset` 有记录 `m_ID = «23»`, `m_isRaceTagId = «2522»`
- **And** `[tags.«2522»]` 已存在，`type = "bool"`、`bool_kind = "eq1"`（人已标注）
- **When** 执行 Step 5
- **Then** `race_id = «23»`、`type` 保持 `"bool"`、`bool_kind` 保持 `"eq1"`

### 新 tag ID — 创建条目

- **Given** `CARD_RACE.asset` 有记录 `m_isRaceTagId = «9999»`
- **And** `[tags.«9999»]` 不存在
- **When** 执行 Step 5
- **Then** 创建新条目：`type = "unknown"`、`status = "new"`

### 种族名降级链 — minion_type 查不到 → TAG_RACE 枚举名 → m_ID

- **Given** `CARD_RACE.asset` 有记录 `m_ID = «999»`, `m_isRaceTagId = «2524»`，但 `metadata.minion_type` 中无值 «999»
- **And** `[tags.«2524»]` 的 `name = ""`
- **When** 执行 Step 5
- **Then** `name` 用 `TAG_RACE` 枚举名兜底

### 种族名降级链 — 全部失败 → m_ID

- **Given** `CARD_RACE.asset` 有记录 `m_ID = «999»`, `m_isRaceTagId = «2524»`
- **And** `metadata.minion_type` 和 `TAG_RACE` 枚举中均无此值
- **And** `[tags.«2524»]` 的 `name = ""`
- **When** 执行 Step 5
- **Then** `name = "999"`（m_ID 数字字符串兜底）

### 种族 tag 从 CARD_RACE 消失 — 清除 race_id

- **Given** 上轮 `[tags.«2524»]` 有 `race_id = «20»`、`type = "bool"`
- **And** 本轮 `CARD_RACE.asset` 中无 `m_isRaceTagId = «2524»` 的记录
- **When** 执行 Step 5
- **Then** 清除 `race_id`，`type` 保持 `"bool"`（人工字段不覆盖）

---

## Step 6：KEYWORD_TEXT → is_keyword + keyword_text

### 匹配已有 tag — 写入关键字信息

- **Given** `KEYWORD_TEXT.asset` 有记录 `m_tagId = «190»`, `m_name = "GLOBAL_KEYWORD_TAUNT"`, `m_text = "GLOBAL_KEYWORD_TAUNT_TEXT"`
- **And** `[tags.«190»]` 已存在，`type = "unknown"`
- **When** 执行 Step 6
- **Then** `keyword_name = «GLOBAL.txt 中 GLOBAL_KEYWORD_TAUNT 的中文»`、`keyword_text = «GLOBAL.txt 中 GLOBAL_KEYWORD_TAUNT_TEXT 的中文»`
- **And** `type = "bool"`、`bool_kind = "undecided"`

### 匹配已有 tag — type 已有标注则不覆盖 bool

- **Given** `KEYWORD_TEXT.asset` 有记录 `m_tagId = «190»`
- **And** `[tags.«190»]` 已存在，`type = "scalar"`（人已标注）
- **When** 执行 Step 6
- **Then** `type` 保持 `"scalar"`，`bool_kind` 不设置，`keyword_text` 正常写入

### 新 tag ID — 创建条目

- **Given** `KEYWORD_TEXT.asset` 有记录 `m_tagId = «9999»`
- **And** `[tags.«9999»]` 不存在
- **When** 执行 Step 6
- **Then** 创建新条目：`type = "unknown"`、`status = "new"`

### keyword_name 降级链 — GLOBAL.txt 查不到 → m_name → tag_id

- **Given** `KEYWORD_TEXT.asset` 有记录 `m_tagId = «190»`, `m_name = "GLOBAL_KEYWORD_FOO"`，但 `GLOBAL.txt` 中无此 key
- **When** 执行 Step 6
- **Then** `keyword_name = "GLOBAL_KEYWORD_FOO"`（m_name 兜底）

### keyword_name 降级链 — 全部失败 → tag_id

- **Given** `KEYWORD_TEXT.asset` 有记录 `m_tagId = «9999»`, `m_name = ""`
- **When** 执行 Step 6
- **Then** `keyword_name = "9999"`（tag_id 数字字符串兜底）

### keyword_text 降级链 — GLOBAL.txt 查不到 → m_text → tag_id

- **Given** `KEYWORD_TEXT.asset` 有记录 `m_tagId = «190»`, `m_text = "GLOBAL_KEYWORD_FOO_TEXT"`，但 `GLOBAL.txt` 中无此 key
- **When** 执行 Step 6
- **Then** `keyword_text = "GLOBAL_KEYWORD_FOO_TEXT"`（m_text 兜底）

### keyword_text 降级链 — 全部失败 → tag_id

- **Given** `KEYWORD_TEXT.asset` 有记录 `m_tagId = «9999»`, `m_text = ""`
- **When** 执行 Step 6
- **Then** `keyword_text = "9999"`（tag_id 数字字符串兜底）

### 关键字 tag 从 KEYWORD_TEXT 消失 — 删除 keyword_name 和 keyword_text

- **Given** 上轮 `[tags.«190»]` 有 `keyword_name = "嘲讽"`、`keyword_text = "敌人必须攻击该随从。"`
- **And** 本轮 `KEYWORD_TEXT.asset` 中无 `m_tagId = «190»` 的记录
- **When** 执行 Step 6
- **Then** 删除 `keyword_name` 和 `keyword_text` 字段

### CARD_RACE 与 KEYWORD_TEXT tag ID 重叠

- **Given** `CARD_RACE.asset` 有 `m_isRaceTagId = «100»`
- **And** `KEYWORD_TEXT.asset` 有 `m_tagId = «100»`
- **When** 执行 Step 6
- **Then** log error 列出重叠的 tag ID «100»
- **And** Step 6 的 `keyword_text` 覆盖 Step 5 设置的 `race_id`

---

## Step 7：CARD_TAG → card_count + 值校验 + 退役判定

### card_count 统计

- **Given** `card_tag` 表中 tag ID `«48»` 对应 `«3000»` 个不同的 `dbf_id`
- **When** 执行 Step 7a
- **Then** `[tags.«48»]` 的 `card_count = «3000»`

### tag 收录 — 从 card_tag 发现

- **Given** `card_tag` 表中出现 tag ID `«9999»`
- **And** `[tags.«9999»]` 不存在
- **When** 执行 Step 7b
- **Then** 创建新条目：`type = "unknown"`、`status = "new"`

### tag 收录 — 退役 tag 复用警报

- **Given** 上轮 `[tags.«100»]` 有 `status = "retired"`
- **And** `card_tag` 表中出现 tag ID `«100»`
- **When** 执行 Step 7b
- **Then** `status = "review"`、`review_reason = "已退役 tag 重新出现"`

---

## Step 7c：检测人工变更

### 人工标注类型 → 纳入值校验

- **Given** 上轮 `[tags.«100»]` 有 `status = "new"`、`type = "unknown"`
- **And** 人通过编辑器改为 `type = "enum"`、`enum_ref = "class"`
- **When** 执行 Step 7c
- **Then** 该 tag 纳入 Step 7d 值校验

### 人工放弃标注 → pending

- **Given** 上轮 `[tags.«100»]` 有 `status = "done"`、`type = "enum"`
- **And** 人通过编辑器改为 `type = "unknown"`
- **When** 执行 Step 7c
- **Then** `status = "pending"`、删除 `review_reason`，跳过值校验

### pending 状态人工标注类型 → 纳入值校验

- **Given** 上轮 `[tags.«100»]` 有 `status = "pending"`、`type = "unknown"`
- **And** 人通过编辑器改为 `type = "enum"`、`enum_ref = "class"`
- **When** 执行 Step 7c
- **Then** 该 tag 纳入 Step 7d 值校验

### review 状态人工放弃标注 → pending

- **Given** 上轮 `[tags.«100»]` 有 `status = "review"`、`type = "enum"`、`review_reason = "新枚举值: [15]"`
- **And** 人通过编辑器改为 `type = "unknown"`
- **When** 执行 Step 7c
- **Then** `status = "pending"`、删除 `review_reason`，跳过值校验

### retired 状态不参与人工变更检测

- **Given** 上轮 `[tags.«999»]` 有 `status = "retired"`、`type = "unknown"`
- **And** 人通过编辑器改为 `type = "enum"`、`enum_ref = "class"`
- **When** 执行 Step 7c
- **Then** 该 tag 不纳入 Step 7d 值校验，`status` 保持 `"retired"`

---

## Step 7d：值校验 — 类型违背

### enum — 新枚举值触发 review

- **Given** `[tags.«199»]` 有 `type = "enum"`、`enum_ref = "class"`、`status = "done"`
- **And** 上轮 `metadata.class` 不含值 `«15»`
- **And** `card_tag` 表中 tag `«199»` 出现值 `«15»`
- **When** 执行 Step 7d
- **Then** `status = "review"`、`review_reason = "新枚举值: [«15»]"`

### bitfield — 新 bit 位触发 review

- **Given** `[tags.«200»]` 有 `type = "bitfield"`、`bit_enum = "minion_type"`、`status = "done"`
- **And** 上轮 `metadata.minion_type` 不含值 `«8»`
- **And** `card_tag` 表中 tag `«200»` 出现 bit 位 `«8»`
- **When** 执行 Step 7d
- **Then** `status = "review"`、`review_reason = "新 bit 位: [«8»]"`

### scalar — 不触发

- **Given** `[tags.«48»]` 有 `type = "scalar"`、`status = "done"`
- **And** `card_tag` 表中 tag `«48»` 出现任意值
- **When** 执行 Step 7d
- **Then** `status` 保持 `"done"`

### bool undecided + ≥2 的值 → review

- **Given** `[tags.«300»]` 有 `type = "bool"`、`bool_kind = "undecided"`、`status = "done"`
- **And** `card_tag` 表中 tag `«300»` 出现值 `«0»`、`«1»`、`«2»`
- **When** 执行 Step 7d
- **Then** `status = "review"`、`review_reason = "bool_kind 未决定，存在 >=2 的值: [«2»]"`

### bool eq1 — 不触发

- **Given** `[tags.«300»]` 有 `type = "bool"`、`bool_kind = "eq1"`、`status = "done"`
- **And** `card_tag` 表中 tag `«300»` 出现值 `«2»`
- **When** 执行 Step 7d
- **Then** `status` 保持 `"done"`

### bool ge1 — 不触发

- **Given** `[tags.«301»]` 有 `type = "bool"`、`bool_kind = "ge1"`、`status = "done"`
- **And** `card_tag` 表中 tag `«301»` 出现值 `«2»`
- **When** 执行 Step 7d
- **Then** `status` 保持 `"done"`

### card_id / deck_id / subset_id / tag_id — 不触发

- **Given** `[tags.«100»]` 有 `type = "card_id"`、`status = "done"`
- **And** `card_tag` 表中 tag `«100»` 出现任意值
- **When** 执行 Step 7d
- **Then** `status` 保持 `"done"`

---

## Step 7d：引用完整性

### enum_ref 缺失 → review

- **Given** `[tags.«100»]` 有 `type = "enum"`、`enum_ref` 缺失、`status = "done"`
- **When** 执行 Step 7d
- **Then** `status = "review"`、`review_reason = "enum_ref 未设置"`

### bit_enum 缺失 → review

- **Given** `[tags.«200»]` 有 `type = "bitfield"`、`bit_enum` 缺失、`status = "done"`
- **When** 执行 Step 7d
- **Then** `status = "review"`、`review_reason = "bit_enum 未设置"`

### bit_enum 指向不存在的 key → review

- **Given** `[tags.«200»]` 有 `type = "bitfield"`、`bit_enum = "nonexistent"`、`status = "done"`
- **And** `metadata` 中无 `nonexistent` key
- **When** 执行 Step 7d
- **Then** `status = "review"`、`review_reason = "metadata key nonexistent 不存在"`

### 类型违背 + 引用完整性同时触发

- **Given** `[tags.«199»]` 有 `type = "enum"`、`enum_ref` 缺失、`status = "done"`
- **And** `card_tag` 表中出现不在上轮 metadata 中的新枚举值
- **When** 执行 Step 7d
- **Then** `review_reason` 包含两条原因

---

## Step 7d：acknowledged 白名单

### acknowledged 排除整张卡

- **Given** `[tags.«199»]` 有 `acknowledged = [«123»]`、`status = "done"`
- **And** `card_tag` 表中 tag `«199»` 有 dbf_id `«123»` 的值 `«15»`（新枚举值）和 dbf_id `«456»` 的值 `«15»`
- **When** 执行 Step 7d
- **Then** dbf_id `«123»` 的值被排除，dbf_id `«456»` 的值 `«15»` 仍触发 `review`

### acknowledged 全排除 — 不触发

- **Given** `[tags.«199»]` 有 `acknowledged = [«123», «456»]`、`status = "done"`
- **And** `card_tag` 表中 tag `«199»` 所有出现值 `«15»` 的 dbf_id 都在 acknowledged 列表中
- **When** 执行 Step 7d
- **Then** 无剩余违规，`status` 保持 `"done"`

---

## Step 7d：状态转换

### 校验通过 → done

- **Given** `[tags.«199»]` 有 `status = "review"`、`type = "enum"`、`enum_ref = "class"`、`review_reason = "新枚举值: [15]"`
- **And** 本轮无新违规
- **When** 执行 Step 7d
- **Then** `status = "done"`、`review_reason` 删除

### review + type=unknown 通过 → pending

- **Given** `[tags.«100»]` 有 `status = "review"`、`type = "unknown"`
- **And** 本轮无新违规（unknown 类型不触发校验）
- **When** 执行 Step 7d
- **Then** `status = "pending"`（而非 `"done"`）

---

## Step 7e：退役判定

### 从全部来源消失 → retired

- **Given** 上轮 `[tags.«999»]` 有 `status = "done"`
- **And** tag ID `«999»` 不在 GAME_TAG、CARD_RACE、KEYWORD_TEXT、card_tag 任何来源中
- **When** 执行 Step 7e
- **Then** `status = "retired"`、`card_count = 0`、删除 `review_reason`

### 仅从 GAME_TAG 消失 — 不退役

- **Given** 上轮 `[tags.«100»]` 有 `status = "done"`、`game_tag_name = "SOME_TAG"`
- **And** tag ID `«100»` 不在 GAME_TAG 枚举中
- **And** tag ID `«100»` 仍在 card_tag 表中出现
- **When** 执行 Step 7e
- **Then** `status` 保持 `"done"`

### 仅从 card_tag 消失 — 不退役

- **Given** 上轮 `[tags.«100»]` 有 `status = "done"`、`game_tag_name = "SOME_TAG"`
- **And** tag ID `«100»` 仍在 GAME_TAG 枚举中
- **And** tag ID `«100»` 不在 card_tag 表中出现
- **When** 执行 Step 7e
- **Then** `status` 保持 `"done"`

---

## Step 8：收尾 status

### 未被触达 + type=unknown + 同版本 → 保持 new

- **Given** 上轮 `[tags.«100»]` 有 `status = "new"`、`type = "unknown"`、`first_seen_version = «V1»`
- **And** 版本未变，tag 未被任何 step 触达
- **When** 执行 Step 8
- **Then** `status` 保持 `"new"`

### 未被触达 + type=unknown + 版本推进 → pending

- **Given** 上轮 `[tags.«100»]` 有 `status = "new"`、`type = "unknown"`、`first_seen_version = «V1»`
- **And** 当前版本为 «V2»，tag 未被任何 step 触达
- **When** 执行 Step 8
- **Then** `status = "pending"`

### 未被触达 + type!=unknown → done

- **Given** 上轮 `[tags.«48»]` 有 `status = "done"`、`type = "scalar"`
- **And** tag 未被任何 step 触达
- **When** 执行 Step 8
- **Then** `status` 保持 `"done"`

---

## Step 9：合并写入

### 原子写入 — 先写临时文件再替换

- **Given** 管道执行完成，准备写入 `config/tag_registry.toml`
- **When** 执行 Step 9
- **Then** 先写入 `config/tag_registry.toml.tmp`
- **And** `os.replace()` 替换为正式文件
- **And** 写入过程中崩溃不会损坏已有的 `tag_registry.toml`

---

## 人工字段保留

### 人工字段不被管道覆盖

- **Given** 上轮 `[tags.«48»]` 有人工字段 `name = "法力值消耗"`、`type = "scalar"`
- **When** 管道重跑
- **Then** `name` 和 `type` 保持原值，不被自动字段覆盖

### first_seen_version 不被覆盖

- **Given** 上轮 `[tags.«48»]` 有 `first_seen_version = «V1»`
- **When** 管道在版本 «V2» 重跑
- **Then** `first_seen_version` 保持 `«V1»`
