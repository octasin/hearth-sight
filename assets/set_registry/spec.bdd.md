# set_registry 验收场景

所有 fatal 退出场景写入 `config/logs/assets/set_registry.log`，退出码 ≠ 0。skip（重复运行）仅写日志，退出码 0。

---

## 1. 版本检测

### Scenario: 首次运行 — 无已有 set_registry.toml

- **Given** `config/set_registry.toml` 不存在
- **And** PG `version` 表有记录 `version_name = «V1»`, `core_hash = «H1»`
- **When** 运行管道
- **Then** 正常执行全部步骤

### Scenario: 版本未变 — 跳过

- **Given** `config/set_registry.toml` 存在且 `metadata.version = «V1»`、`metadata.core_hash = «H1»`
- **And** PG `version` 表最新记录为 `version_name = «V1»`, `core_hash = «H1»`
- **When** 运行管道
- **Then** 跳过退出，不修改任何文件

### Scenario: 版本变更 — 重新处理

- **Given** `config/set_registry.toml` 存在且 `metadata.version = «V1»`
- **And** PG `version` 表最新记录为 `version_name = «V2»`, `core_hash = «H2»`
- **When** 运行管道
- **Then** 正常执行全部步骤

### Scenario: 版本表为空 → fatal

- **Given** PG `version` 表无记录
- **When** 运行管道
- **Then** fatal 退出

---

## 2. 加载已有记录

### Scenario: 提取已有 is_wild

- **Given** 上轮 `set_registry.toml` 中 `[set.2]` 有 `is_wild = true`
- **When** Step 2 加载已有记录
- **Then** `{2: true}` 被载入用于 Step 10 保护

### Scenario: 提取已有非空 name

- **Given** 上轮 `set_registry.toml` 中 `[set.3]` 有 `name = "经典"`
- **When** Step 2 加载已有记录
- **Then** `{3: "经典"}` 被载入用于 Step 10 兜底

### Scenario: 空 name 不载入保护

- **Given** 上轮 `set_registry.toml` 中 `[set.999]` 的 `name = ""`
- **When** Step 2 加载已有记录
- **Then** 该条目不进入 name 保护映射

---

## 3. 提取 CARD_SET

### Scenario: CARD_SET asset 正常提取

- **Given** dbf.unity3d 中有 `CARD_SET.asset`
- **When** 调用 `dbf.read_records("CARD_SET")`
- **Then** 返回 records 列表，每条含 `m_ID`、`m_releaseOrder`、`m_isCollectible` 等字段

### Scenario: CARD_SET asset 缺失 → fatal

- **Given** dbf.unity3d 中无 `CARD_SET.asset`
- **When** 调用 `dbf.read_records("CARD_SET")`
- **Then** fatal

---

## 4. 提取 EventMap

### Scenario: EventMap 正常提取

- **Given** dbf.unity3d 中有 `EventMap.asset`
- **When** 调用 `dbf.read_event_map()`
- **Then** 返回 `{event_id: event_name}` 字典

### Scenario: EventMap 缺失 → error 降级

- **Given** dbf.unity3d 中无 `EventMap.asset`
- **When** 调用 `dbf.read_event_map()`
- **Then** log error
- **And** 所有 set 的 `standard_event` 为空字符串
- **And** 管道继续执行

---

## 5. 提取 TAG_CARD_SET 枚举

### Scenario: 枚举正常提取

- **Given** `Assembly-CSharp.dll` 存在
- **When** 调用 `enum_extractor.extract("TAG_CARD_SET")`
- **Then** 返回 `{set_id: "ENUM_NAME"}` 字典

### Scenario: enum_extractor 失败 → fatal

- **Given** `enum_extractor.extract("TAG_CARD_SET")` 退出码 ≠ 0
- **When** 执行 Step 5
- **Then** fatal

---

## 6. 解析 s_cardSetNames

### Scenario: 正常解析

- **Given** `GameStrings.cs` 中存在 `s_cardSetNames` Map
- **When** 调用 `game_strings.load_map("s_cardSetNames")`
- **Then** 返回 `{enum_name: GLOBAL_KEY}` 字典，如 `{"ICECROWN": "GLOBAL_CARD_SET_ICECROWN"}`

### Scenario: GameStrings.cs 缺失或不可解析 → error 降级

- **Given** `GameStrings.cs` 不存在或解析失败
- **When** 调用 `game_strings.load_map("s_cardSetNames")`
- **Then** log error，字典为空
- **And** 管道继续执行

---

## 7. 加载 GLOBAL.txt

### Scenario: GLOBAL.txt 正常加载

- **Given** `Strings/zhCN/GLOBAL.txt` 存在
- **When** 调用 `strings.load("zhCN", "GLOBAL")`
- **Then** 返回 `{GLOBAL_KEY: "中文"}` 字典

### Scenario: GLOBAL.txt 缺失 → error 降级

- **Given** `Strings/zhCN/GLOBAL.txt` 不存在
- **When** 调用 `strings.load("zhCN", "GLOBAL")`
- **Then** log error，字典为空
- **And** 管道继续执行

---

## 8. 解析中文名

### Scenario: 三级查找全部命中

- **Given** CARD_SET record `m_ID = «3»`
- **And** `TAG_CARD_SET` 枚举中 `«3» → "EXPERT1"`
- **And** `s_cardSetNames` 中 `"EXPERT1" → "GLOBAL_CARD_SET_EXPERT1"`
- **And** `GLOBAL.txt` 中 `"GLOBAL_CARD_SET_EXPERT1" → "经典"`
- **When** 执行 Step 8
- **Then** `name = "经典"`

### Scenario: GLOBAL.txt 查不到 → 兜底为空

- **Given** CARD_SET record `m_ID = «3»`
- **And** TAG_CARD_SET → "EXPERT1" → GLOBAL_KEY 存在
- **And** GLOBAL.txt 中查不到该 GLOBAL_KEY
- **When** 执行 Step 8
- **Then** `name = ""`（由 Step 10 已有 name 保护兜底）

### Scenario: s_cardSetNames 查不到 → 兜底为空

- **Given** CARD_SET record `m_ID = «999»`
- **And** TAG_CARD_SET 枚举存在 `«999» → "UNKNOWN_SET"`
- **And** `s_cardSetNames` 中无 `"UNKNOWN_SET"`
- **When** 执行 Step 8
- **Then** `name = ""`

### Scenario: TAG_CARD_SET 枚举查不到 → 兜底为空

- **Given** CARD_SET record `m_ID = «999»`
- **And** TAG_CARD_SET 枚举中不存在值 `«999»`
- **When** 执行 Step 8
- **Then** `name = ""`

---

## 9. 加载年份名

### Scenario: GLUE.txt 正常加载

- **Given** `Strings/zhCN/GLUE.txt` 存在且包含偶数年和奇数年条目
- **When** 调用 `strings.load("zhCN", "GLUE")`
- **Then** 返回包含年份名字典
- **And** `even_year_name` 和 `odd_year_name` 写入 metadata

### Scenario: GLUE.txt 缺失 → error 降级

- **Given** `Strings/zhCN/GLUE.txt` 不存在
- **When** 调用 `strings.load("zhCN", "GLUE")`
- **Then** log error，年份名为空字符串
- **And** 管道继续执行

---

## 10. 构建 set 条目 — 自动字段

### Scenario: 自动字段直接映射

- **Given** CARD_SET record: `m_ID=3`, `m_releaseOrder=2`, `m_isCollectible=1`, `m_isExpansionCardSet=0`, `m_craftableWhenWild=0`
- **And** EventMap 中 `m_setFilterEvent` → `"always"`，`m_standardEvent` → `"never"`
- **When** 构建条目
- **Then** `enum_name` 取自 TAG_CARD_SET 枚举
- **And** `release_order = 2`
- **And** `is_collectible = true`
- **And** `is_expansion = false`
- **And** `craftable_when_wild = false`
- **And** `set_filter_event = "always"`
- **And** `standard_event = "never"`

### Scenario: set_filter_event 在 EventMap 中查不到

- **Given** CARD_SET record 的 `m_setFilterEvent` 值不在 EventMap 中
- **When** 解析事件
- **Then** `set_filter_event = ""`

### Scenario: enum_name 查不到则字段缺失

- **Given** CARD_SET record `m_ID = «999»`
- **And** TAG_CARD_SET 枚举中不存在值 `«999»`
- **When** 构建条目
- **Then** 该条目不包含 `enum_name` 字段

---

## 11. 构建 set 条目 — 人工字段保护

### Scenario: name 解析出非空 → 覆盖

- **Given** 上轮 `[set.3]` 的 `name = "旧经典"`
- **And** 本轮 Step 8 解析出 `name = "经典"`
- **When** 构建条目
- **Then** `name = "经典"`（本轮解析值覆盖）

### Scenario: name 解析为空 → 回退已有值

- **Given** 上轮 `[set.3]` 的 `name = "经典"`（人手动输入）
- **And** 本轮 Step 8 解析出 `name = ""`（游戏数据不完整）
- **When** 构建条目
- **Then** `name = "经典"`（保留已有非空值）

### Scenario: name 解析为空 + 已有值为空 → 空字符串

- **Given** 上轮 `[set.999]` 的 `name = ""`
- **And** 本轮 Step 8 解析出 `name = ""`
- **When** 构建条目
- **Then** `name = ""`

### Scenario: is_wild 已有记录 → 保留原值

- **Given** 上轮 `[set.3]` 的 `is_wild = true`
- **And** 本轮推导新值为 `false`
- **When** 构建条目
- **Then** `is_wild = true`（人工值不覆盖）

### Scenario: is_wild 新系列 → 写入推导值

- **Given** CARD_SET 记录 `m_ID = «999»` 在上轮 set_registry 中不存在
- **And** 该系列 `is_collectible = true`、`set_id NOT IN (17, 1586, 1705)`、`set_filter_event = "always"`
- **When** 构建条目
- **Then** `is_wild = true`（写推导值）

---

## 12. is_standard 推导

### Scenario: always → true

- **Given** `standard_event = "always"`
- **When** 推导 is_standard
- **Then** `is_standard = true`

### Scenario: never → false

- **Given** `standard_event = "never"`
- **When** 推导 is_standard
- **Then** `is_standard = false`

### Scenario: pre_set_rotation_N — N > rotate_year → true

- **Given** `rotate_year = 2026`
- **And** `standard_event = "pre_set_rotation_2027"`
- **When** 推导 is_standard
- **Then** `is_standard = true`（尚未退场）

### Scenario: pre_set_rotation_N — N ≤ rotate_year → false

- **Given** `rotate_year = 2026`
- **And** `standard_event = "pre_set_rotation_2026"`
- **When** 推导 is_standard
- **Then** `is_standard = false`（已退场）

### Scenario: post_set_rotation_N — N ≤ rotate_year → true

- **Given** `rotate_year = 2026`
- **And** `standard_event = "post_set_rotation_2026"`
- **When** 推导 is_standard
- **Then** `is_standard = true`（已入场）

### Scenario: post_set_rotation_N — N > rotate_year → false

- **Given** `rotate_year = 2026`
- **And** `standard_event = "post_set_rotation_2027"`
- **When** 推导 is_standard
- **Then** `is_standard = false`（尚未入场）

### Scenario: 不规范的 standard_event → 字段缺失

- **Given** `standard_event = "some_unknown_event"`
- **When** 推导 is_standard
- **Then** 不写入 `is_standard` 字段

### Scenario: standard_event 为空 → 字段缺失

- **Given** `standard_event = ""`
- **When** 推导 is_standard
- **Then** 不写入 `is_standard` 字段

---

## 13. is_wild 推导

### Scenario: 可收集 + 不在排除列表 + 可见 → true

- **Given** `is_collectible = true`
- **And** `set_id = 3`（不在排除列表 17/1586/1705）
- **And** `set_filter_event = "always"`
- **When** 推导 is_wild
- **Then** `is_wild = true`

### Scenario: 不可收集 → false

- **Given** `is_collectible = false`
- **When** 推导 is_wild
- **Then** `is_wild = false`

### Scenario: set_id 在硬编码排除列表 → false

- **Given** `is_collectible = true`
- **And** `set_id = 17`（HERO_SKINS）
- **When** 推导 is_wild
- **Then** `is_wild = false`

### Scenario: set_filter_event = "never" → false

- **Given** `is_collectible = true`
- **And** `set_id = 3`
- **And** `set_filter_event = "never"`
- **When** 推导 is_wild
- **Then** `is_wild = false`

### Scenario: 不认识的 set_filter_event → 默认可见（true）

- **Given** `is_collectible = true`
- **And** `set_filter_event = "unknown_event"`
- **When** 推导 is_wild
- **Then** `is_wild = true`（倾向于多收录，由人工排除）

---

## 14. 写入

### Scenario: 原子写入

- **Given** 管道执行完成，准备写入 `config/set_registry.toml`
- **When** 执行 Step 11
- **Then** 先写入 `config/set_registry.toml.tmp`
- **And** `os.replace()` 替换为正式文件
- **And** 写入过程中崩溃不会损坏已有的 `set_registry.toml`

### Scenario: set 按 ID 升序

- **Given** CARD_SET 记录含 `m_ID = 5`、`m_ID = 2`、`m_ID = 8`
- **When** 写入 TOML
- **Then** `[set.2]` 在 `[set.5]` 之前，`[set.5]` 在 `[set.8]` 之前

### Scenario: 字段按固定顺序

- **Given** 构建完成的 set 条目
- **When** 写入 TOML
- **Then** 人工字段在前（`name`、`is_wild`、`is_standard`）
- **And** 自动字段在后（`enum_name`、`release_order`、`is_collectible`、`is_expansion`、`craftable_when_wild`、`set_filter_event`、`standard_event`）

---

## 15. 异常

### Scenario: PG 连接失败

- **Given** PG 不可达
- **When** 尝试查询 version 表
- **Then** fatal
