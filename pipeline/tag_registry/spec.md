# tag_registry — 自动发现与标注管道

从游戏数据源发现 tag、推断元数据、验证标注一致性，写入 `tag_registry.toml`。

> **前置依赖**：`pipeline/version/`、`pipeline/card_raw/`、`pipeline/card_tag/`、`pipeline/full_cs/`、`infra/strings/`、`infra/game_strings/`

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| DLL 枚举 | `infra/enum_extractor/` | `enum_extractor.extract("GAME_TAG")`、`enum_extractor.extract("TAG_CLASS")` 等 |
| `GameStrings.cs` | `infra/game_strings/` | `game_strings.load_map("s_classNames")` 等，返回 `{enum_name: GLOBAL_KEY}` |
| `Strings/zhCN/GLOBAL.txt` | `infra/strings/` 的 `strings.load("zhCN", "GLOBAL")` | 游戏文本 TSV。返回 `{TAG: TEXT}` 字典。Step 4 元数据中文标签 + Step 6 关键字中文描述 |
| dbf asset | `infra/dbf/` | `read_records("CARD_RACE")`（种族限定值）、`read_records("KEYWORD_TEXT")` |
| PG `card_tag` | `card_tag` 表 | card_count 统计 + 值校验数据 |
| PG `version` | `version` 表 | 版本检测 |
| 已有 `tag_registry.toml` | `config/tag_registry.toml` | 上轮管道产出，人工字段续用 |

## 输出

`config/tag_registry.toml` — 数据格式见 `specs/schema/config/tag_registry.md`。

---

## 处理流程

### 1. 版本检测

从 PG `version` 表取最新 `version_name` 和 `core_hash`。无记录 → fatal。

若 `config/tag_registry.toml` 存在且 `metadata.version == version_name` 且 `metadata.core_hash == core_hash` → 跳过退出。

### 2. 加载已有标注

解析 `config/tag_registry.toml`（不存在 → 空）。预处理：`type` 缺失/null → `"unknown"`，`name` 缺失 → `""`。

### 3. 第一层：GAME_TAG → tag 骨架

调用 `enum_extractor.extract("GAME_TAG")`（`infra/enum_extractor/`），返回 `{tag_id: "ENUM_NAME"}` 字典。`is_error` → fatal。产出 tag 骨架 + 记录哪些 tag ID 来自 GAME_TAG 枚举（供 Step 7e 退役判定用）。

对新 tag：`game_tag_name = 枚举名`、`type = "unknown"`、`status = "new"`、`first_seen_version = 当前版本`。生成 `aliases`：`[game_tag_name.lower(), game_tag_name.upper()]`（去重。如 tag 48 → `["cost", "COST"]`）。`tag{id}` 不走 aliases——搜索器内建 `tag{id}` 为裸数值查询路径，不参与枚举翻译和合成展开。
对已有 tag：更新 `game_tag_name`（追踪重命名），刷新 `aliases`（按相同规则重新生成 + 保留人编辑的条目），保留所有人工字段和 `first_seen_version`。若上轮 `status = "retired"` → `review`（`review_reason = "已退役 tag 重新出现"`）。

### 4. 第二层：元数据提取

为 8 个 metadata key 提取 `{枚举值: "中文标签"}` 映射。

**数据链路**：

```
enum_extractor.extract() → {value: enum_name}       ← 权威值集合（infra/enum_extractor/）
       +
game_strings.load_map() → {enum_name: GLOBAL_KEY}   ← GLOBAL_KEY 来源（infra/game_strings/）
       +
GLOBAL.txt     → {GLOBAL_KEY: "中文"}              ← 标签来源
       ↓
metadata.<key> = {value: "中文" | enum_name}       ← 查不到中文标签时用 enum_name 兜底
```

**8 个 metadata key 对应关系**：

| metadata key | GameStrings Map 变量 | 枚举类型 |
|-------------|---------------------|---------|
| `class` | `s_classNames` | `TAG_CLASS` |
| `minion_type` | `s_raceNames` | `TAG_RACE` |
| `rarity` | `s_rarityNames` | `TAG_RARITY` |
| `card_type` | `s_cardTypeNames` | `TAG_CARDTYPE` |
| `spell_school` | `s_spellSchoolNames` | `TAG_SPELL_SCHOOL` |
| `role` | `s_roleNames` | `TAG_ROLE` |
| `premium` | `s_premiumNames` | `TAG_PREMIUM` |
| `mercenary_faction` | `s_mercenaryFactionNames` | `TAG_LETTUCE_FACTION` |

**处理步骤**：

1. 用 `enum_extractor.extract()` 分别提取 8 个枚举类型，得到 `{value: enum_name}` 字典。单个失败 → error，跳过该 metadata key，其余继续。

2. 对每个 metadata key，调用 `game_strings.load_map(map_field_name)`（`infra/game_strings/`）获取 `{enum_name: GLOBAL_KEY}` 字典。`is_error` → error，跳过该 metadata key，其余继续。

3. 调用 `strings.load("zhCN", "GLOBAL")`（`infra/strings`），得到 `{GLOBAL_KEY: "中文"}` 字典。

4. 三表联结合并：
   - `enum value → enum_name`（来自 enum_extractor）
   - `enum_name → GLOBAL_KEY`（优先查 `game_strings.load_map()` 结果，查不到则按 `GLOBAL_<PREFIX>_<ENUM_NAME>` 规律构造）
   - `GLOBAL_KEY → 中文标签`（查 GLOBAL.txt）
   - 最终查不到中文标签时，用 `enum_name` 兜底

5. 写入 metadata（两层维护）：

   **values 层**：`[metadata.<key>]` 直接写入本轮提取的 `{枚举值: 中文标签}`（全量覆盖）。

   **fallback 层**：`[metadata.<key>.fallback]` 历史全集：
   - 首次运行 → fallback 全抄 values
   - 后续每轮 → values 中消失的值追加到 fallback（保留上轮 values 中的标签值）
   - fallback 条目永不删除，管道不覆盖已有条目

Step 7d 值校验使用 **Step 2 加载的上轮 metadata 合并视图**（`{**fallback, **values}`），而非本轮 Step 4 刚提取的新 metadata。否则新版本新增的枚举值在 Step 4 入 metadata 后，Step 7d 会认为它们是"已知值"而不触发 review。

### 5. 第三层：CARD_RACE → race_id

调用 `dbf.read_records("CARD_RACE")`（字段结构见 `knowledge/game/dbf-exports/CARD_RACE.json`）。`dbf.is_error(records)` → error，跳过 Step 5。

匹配 `m_isRaceTagId == tag.id`：
- `race_id = m_ID`
- 写入 `name = name or "中文种族名"`，降级链：`metadata.minion_type[m_ID]` 中文 → TAG_RACE 枚举名 → `m_ID`（数字字符串）
- `type = type or "bool"`（已有标注则保留，否则设为 `"bool"`）
- 若 `type == "bool"` 且 `bool_kind` 缺失 → `bool_kind = "undecided"`

对不存在的 tag ID → 新条目：`type = "unknown"`、`status = "new"`、`first_seen_version = 当前版本`。

上轮有 `race_id` 但本轮 CARD_RACE 中不存在 → 清除 `race_id`（跟随最新数据）。

### 6. 第四层：KEYWORD_TEXT → keyword_text

执行前先检查 Step 5 和 Step 6 的 tag ID 是否有重叠。CARD_RACE 和 KEYWORD_TEXT 的 tag ID 应当正交——若有重叠，log error 列出重叠的 tag ID，Step 6 的值覆盖 Step 5。

调用 `dbf.read_records("KEYWORD_TEXT")`（字段结构见 `knowledge/game/dbf-exports/KEYWORD_TEXT.json`）。`dbf.is_error(records)` → error，跳过 Step 6。

匹配 `m_tagId == tag.id`：
- 用 `m_name` 查 `strings.load("zhCN", "GLOBAL")` → 写入 `keyword_name = "中文"`，降级链：中文 → `m_name` → tag_id（数字字符串）
- 用 `m_text` 查 `strings.load("zhCN", "GLOBAL")` → 写入 `keyword_text = "中文"`，降级链：中文 → `m_text` → tag_id（数字字符串）
- 若 `type == "unknown"` → `type = "bool"`、`bool_kind = "undecided"`

对不存在的 tag ID → 新条目：`type = "unknown"`、`status = "new"`、`first_seen_version = 当前版本`。

上轮有 `keyword_text` 但本轮 KEYWORD_TEXT 中不存在 → 删除 `keyword_name` 和 `keyword_text` 字段（跟随最新数据）。

### 7. 第五层：CARD_TAG → card_count + 值校验 + 退役判定

#### 7a. card_count 统计

从 `card_tag` 表查询：

```sql
SELECT tag_id, COUNT(DISTINCT dbf_id) AS cnt
FROM card_tag
WHERE version_id = %s
GROUP BY tag_id
```


#### 7b. tag 收录

从 `card_tag` 表查询当前版本所有在用的 tag ID：

```sql
SELECT DISTINCT tag_id FROM card_tag WHERE version_id = %s
```

对每个 tag ID：
- 已存在 → 保留人工字段。`retired` → `review`（`review_reason = "已退役 tag 重新出现"`）。其余 status 不变
- 不存在 → 新条目：`type = "unknown"`、`status = "new"`、`first_seen_version = 当前版本`

#### 7c. 检测人工变更

仅对已有 tags 中的 4 种活跃 status（retired 不检查）：
- `new`/`pending` + `type != "unknown"` → 人工标注了类型，纳入值校验
- `done`/`review` + `type == "unknown"` → 人工放弃标注 → `status = "pending"`，删除 `review_reason`，跳过值校验

#### 7d. 值校验

对 `status = done/review` 或 7c 检测到人工标注了 type 的 tag 执行校验。

数据源：`card_tag` 表 `WHERE version_id = %s AND tag_id = ANY(%s)`。

**类型违背**（比对 Step 2 加载的上轮 metadata，非本轮 Step 4 新 metadata）：

| type | 触发条件 | review_reason |
|------|---------|---------------|
| `enum` | 出现不在上轮 metadata `values` 中的新值 | `"新枚举值: <vals>"` |
| `bitfield` | 出现上轮 metadata `values` 不存在的 bit 位 | `"新 bit 位: <bits>"` |
| `scalar`/`unknown` | 不触发 | — |
| `card_id`/`deck_id`/`subset_id`/`tag_id` | 不触发（引用类型无法校验） | — |

`type = "bool"` + `bool_kind = "undecided"` + 出现 ≥2 的值 → `status = "review"`、`review_reason = "bool_kind 未决定，存在 >=2 的值: <vals>"`。`eq1` / `ge1` 不触发。

**引用完整性**（比对上轮 metadata）：
- `type = "enum"` + `enum_ref` 缺失 → `review_reason = "enum_ref 未设置"`
- `type = "bitfield"` + `bit_enum` 缺失 → `review_reason = "bit_enum 未设置"`
- `enum_ref`/`bit_enum` 指向不存在的 metadata key → `review_reason = "metadata key <key> 不存在"`

校验前先按 `acknowledged` 列表过滤：从 `card_tag` 查询结果中剔除 `dbf_id IN acknowledged` 的行，再对剩余行取 distinct values 做校验。acknowledged 卡牌的 tag 值不参与任何类型违背检测。

全部通过 → `status = "done"`，删除 `review_reason`。例外：若 `type = "unknown"` → `status = "pending"`（人放弃了标注，不应直接回 done）。有违背 → `status = "review"`，填写 `review_reason`。

#### 7e. 退役判定

不在 Step 3 GAME_TAG 枚举、Step 5 CARD_RACE、Step 6 KEYWORD_TEXT、Step 7b `card_tag` 查询结果中的已有 tag → `status = "retired"`、`card_count = 0`、删除 `review_reason`。

### 8. 收尾 status

未被以上步骤触达的 tag（保留上轮 status），按类型补判：

- `type = "unknown"` + `first_seen_version = 当前版本` → `"new"`
- `type = "unknown"` + `first_seen_version ≠ 当前版本` → `"pending"`
- `type != "unknown"` → `"done"`

### 9. 合并写入

原子写入 `config/tag_registry.toml`：先写 `.tmp`，`os.replace()`。

## 状态机

### 自动转换

```
new     → retired   （从所有来源消失）
new     → pending   （版本推进，type 仍 unknown）
new     → done      （人工标注 type + 值校验通过）
new     → review    （人工标注 type + 值校验不通过）
pending → retired   （消失）
pending → done      （人工标注 type + 值校验通过）
pending → review    （人工标注 type + 值校验不通过）
done    → retired   （消失）
done    → review    （类型违背 / 引用完整性违规）
done    → pending   （人工放弃标注：type 改为 unknown）
review  → retired   （消失）
retired → review    （复用警报）
review  → done      （重跑校验通过）
review  → pending   （人工放弃标注：type 改为 unknown）
```

### 人工驱动（编辑器修改后下次管道运行）

- 旧 `new`/`pending`/`done`/`review` + type 从 unknown → 非 unknown → 值校验 → `done` 或 `review`
- 旧 `new`/`pending`/`done`/`review` + type 从非 unknown → unknown → `pending`
- `retired` 的 type 变更在 tag 重新出现前不会被检测到

## 首次运行

无旧 `tag_registry.toml`：
- 所有 tag：`type = "unknown"`、`name = ""`、`status = "new"`、`first_seen_version = 当前版本`
- 不执行值校验（无 done tag）
- 不执行退役判定（无旧 tag）
- `metadata.version = 当前 version_name`、`metadata.core_hash = 当前 core_hash`，fallback 层全抄 values

## 日志与错误处理

日志写入 `logs/pipeline/tag_registry.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / card_tag 表无数据 / `enum_extractor.extract("GAME_TAG")` 失败 / PG 连接失败 |
| **error** | CARD_RACE asset 缺失（跳过 Step 5）/ KEYWORD_TEXT asset 缺失（跳过 Step 6）/ GLOBAL.txt 缺失 / 单个 metadata key 的 `enum_extractor.extract()` 失败（跳过该 key）/ 单个 metadata key 的 `game_strings.load_map()` 失败（跳过该 key） |

