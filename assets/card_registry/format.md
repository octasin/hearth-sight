# card_registry — TOML 格式

`artifacts/card_registry.toml` 的字段定义。

## 顶层结构

```toml
[metadata]
version = "..."

[fields.<field_name>]
...
```

## metadata

| 字段 | 类型 | 说明 |
|------|------|------|
| `version` | string | 游戏版本号，如 `"36.0.0.246003"`。管道写入 |
| `core_hash` | string | 版本指纹。管道写入 |

## fields

每个 CARD.asset 字段一个 `[fields.<field_name>]` section，field_name 是 CARD asset 中的原始字段名（如 `m_ID`、`m_name`）。

### 字段属性

| 属性 | 类型 | 谁写 | 说明 |
|------|------|------|------|
| `type` | string | 管道 | `"locale_string"` / `"string"` / `"number"` |
| `storage` | string | 管道 | DB 存储路径，格式 `表.列` 或 `表.列.jsonb键` |
| `name` | string | 人 | 中文显示名。**缺失 = 不在搜索/UI 中暴露** |
| `aliases` | list[string] | 人 | 搜索别名。默认空 |
| `note` | string | 人 | 备注。默认空 |

### type 枚举

| type | 含义 | CARD asset 原始形态 | 搜索行为 |
|------|------|---------------------|---------|
| `locale_string` | 多语言文本 | dict（含 m_locValues） | 字符串匹配，跨 locale |
| `string` | 单字符串 | str；或 int 但被管道转为事件名 | 字符串匹配 |
| `number` | 数值 | int（非 Event 结尾） | 数值比较 |

### storage 格式

```
card_raw.<column>              → 直接取 card_raw 表中的列
card_raw.data.<key>            → card_raw.data JSONB 中的键
card_locale.<column>           → card_locale 表中的列（需 locale JOIN）
card_text.<column>             → card_text 表中的列（需 locale JOIN）
```

示例：

```toml
[fields.m_ID]
type = "number"
storage = "card_raw.dbf_id"

[fields.m_name]
type = "locale_string"
storage = "card_locale.name"

[fields.m_artistName]
type = "string"
storage = "card_raw.artist_name"

[fields.m_cardTextBuilderType]
type = "number"
storage = "card_raw.data.m_cardTextBuilderType"
```

### 管道写入规则

- **type + storage**：每次运行全量覆盖——管道从 CARD asset 扫描 + 硬编码映射表算出
- **name + aliases + note**：仅在已有 TOML 中该字段已存在且属性非空时保留。新字段或属性为空的字段不写（key 缺失）
- **字段增删**：管道列出当前 CARD asset 所有字段名。旧 TOML 中有但 CARD 中已消失的字段 → 保留（不删除历史字段）；CARD 中新增的字段 → 追加

### 完整示例

```toml
[metadata]
version = "36.0.0.246003"
core_hash = "41b34d7c"

[fields.m_ID]
type = "number"
storage = "card_raw.dbf_id"

[fields.m_noteMiniGuid]
type = "string"
storage = "card_raw.guid"

[fields.m_name]
type = "locale_string"
storage = "card_locale.name"
name = "名称"
aliases = ["name"]

[fields.m_textInHand]
type = "locale_string"
storage = "card_text.raw_text"
name = "模板"
aliases = ["raw_text"]

[fields.m_flavorText]
type = "locale_string"
storage = "card_locale.flavor_text"
name = "趣味描述"
aliases = ["flavor"]

[fields.m_artistName]
type = "string"
storage = "card_raw.artist_name"
name = "艺术家"
aliases = ["artist"]

[fields.m_shortName]
type = "locale_string"
storage = "card_locale.short_name"

[fields.m_howToGetCard]
type = "locale_string"
storage = "card_locale.how_to_get"

[fields.m_howToGetGoldCard]
type = "locale_string"
storage = "card_raw.data.m_howToGetGoldCard"

[fields.m_howToGetSignatureCard]
type = "locale_string"
storage = "card_raw.data.m_howToGetSignatureCard"

[fields.m_howToGetDiamondCard]
type = "locale_string"
storage = "card_raw.data.m_howToGetDiamondCard"

[fields.m_targetArrowText]
type = "locale_string"
storage = "card_raw.data.m_targetArrowText"

[fields.m_gameplayEvent]
type = "string"
storage = "card_raw.data.m_gameplayEvent"

[fields.m_craftingEvent]
type = "string"
storage = "card_raw.data.m_craftingEvent"

[fields.m_goldenCraftingEvent]
type = "string"
storage = "card_raw.data.m_goldenCraftingEvent"

[fields.m_signatureCraftingEvent]
type = "string"
storage = "card_raw.data.m_signatureCraftingEvent"

[fields.m_diamondCraftingEvent]
type = "string"
storage = "card_raw.data.m_diamondCraftingEvent"

[fields.m_suggestionWeight]
type = "number"
storage = "card_raw.data.m_suggestionWeight"

[fields.m_changeVersion]
type = "number"
storage = "card_raw.data.m_changeVersion"

[fields.m_signatureArtistName]
type = "string"
storage = "card_raw.data.m_signatureArtistName"

[fields.m_creditsCardName]
type = "string"
storage = "card_raw.data.m_creditsCardName"

[fields.m_featuredCardsEvent]
type = "string"
storage = "card_raw.data.m_featuredCardsEvent"

[fields.m_battlegroundsActiveEvent]
type = "string"
storage = "card_raw.data.m_battlegroundsActiveEvent"

[fields.m_battlegroundsEarlyAccessEvent]
type = "string"
storage = "card_raw.data.m_battlegroundsEarlyAccessEvent"

[fields.m_battlegroundsEveryGameEvent]
type = "string"
storage = "card_raw.data.m_battlegroundsEveryGameEvent"

[fields.m_cardTextBuilderType]
type = "number"
storage = "card_raw.data.m_cardTextBuilderType"

[fields.m_watermarkTextureOverride]
type = "string"
storage = "card_raw.data.m_watermarkTextureOverride"
```
