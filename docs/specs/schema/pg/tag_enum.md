# tag_enum — tag 枚举值表

> 精确 DDL 镜像：`sql/schema/tag_enum.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

存储 C# 枚举的 value → label 映射。管线从 `GameStrings.cs` 自动发现所有 `s_*Names` Map 变量，走 `enum_extractor` → `GLOBAL.txt` 翻译链填充。TRUNCATE + INSERT 全量覆盖。

enum / bitfield 的翻译由消费端（搜索、详情面板）实时 JOIN 此表，不在 SQL 中 CASE 穷举。

## DDL

```sql
CREATE TABLE IF NOT EXISTS tag_enum (
    enum_class  TEXT NOT NULL,   -- C# 枚举类型名，如 'TAG_RACE'、'TAG_CARD_SET'、'FormatType'
    variant     TEXT NOT NULL,   -- s_*Names 变量名，如 's_raceNames'、's_raceNamesBattlegrounds'
    value       INTEGER NOT NULL,
    label       locale_text NOT NULL,
    PRIMARY KEY (enum_class, variant, value)
);
```

## 列说明

| 列 | 类型 | 说明 |
|----|------|------|
| `enum_class` | `TEXT` | C# 枚举类型名，从 `Map<EnumType, string>` 泛型参数发现 |
| `variant` | `TEXT` | 原始 `s_*Names` 变量名，区分同一 enum_class 的不同标签集（如 `s_cardSetNames` vs `s_cardSetNamesShortened`） |
| `value` | `INTEGER` | 枚举整数值 |
| `label` | `locale_text` | 14 locale 的枚举名翻译。查不到翻译时降级为 C# enum_name |

## 数据来源

- **枚举发现** — `game_strings.discover_maps()` 扫描 `artifacts/full_cs/GameStrings.cs` 中所有 `Map<EnumType, string>` 声明，产出 `{variant: enum_class}`
- **枚举值** — `enum_extractor.extract(enum_class)` 从 `Assembly-CSharp.dll` 提取 `{value: enum_name}`
- **GLOBAL_KEY 映射** — `game_strings.load_map(variant)` 解析 GameStrings.cs 中的 Map 初始化块，产出 `{enum_name: GLOBAL_KEY}`
- **label 翻译** — `strings.load(locale, "GLOBAL")` 读取 14 locale GLOBAL.txt，按 GLOBAL_KEY 查找翻译文本。查不到或翻译值为空时降级为 `enum_name`
- **版本管理** — 由 `pipeline_meta` 表管理（`table_name = 'tag_enum'`），与 `keyword_text` / `card_race` 一致

## 与 keyword_text / card_race 的对比

| 表 | 键 | 内容 | 变化频率 |
|----|-----|------|---------|
| `keyword_text` | `tag_id` | 关键字 name + text + ref_text | 每版本 |
| `card_race` | `race_id` | 种族 name | 每版本 |
| `tag_enum` | `(enum_class, variant, value)` | 枚举值 → label | 极少 |

三表结构一致——都是管线 TRUNCATE + INSERT，都由 `pipeline_meta` 追踪版本。

## 设计决策

- **variant 用 RAW 变量名**：不推导。`s_raceNames` 和 `s_raceNamesBattlegrounds` 同为 TAG_RACE 但标签不同，需通过 variant 区分。消费端用 `WHERE variant = 's_raceNames'` 过滤常规标签
- **enum_class 从泛型参数发现**：不硬编码。处理 `FormatType`、`RewardItem.UnlockableGameMode` 等非 TAG_ 枚举
- **复合 PK `(enum_class, variant, value)`**：同一枚举值在不同 variant 中可能有不同标签
- **fallback 不使用 GLOBAL_KEY**：GLOBAL_KEY 是内部标识符（`GLOBAL_RACE_PIRATE`），对用户无意义。翻译缺失时直接用 `enum_name`（`PIRATE`）

## 消费端实时查询示例

### enum tag fill（如稀有度 tag 203、类型 tag 202）

```sql
SELECT COALESCE(e.label, '!UNKNOWN:' || ct.value::text)
FROM card_tag ct
LEFT JOIN tag_enum e ON e.enum_class = 'TAG_RARITY' AND e.variant = 's_rarityNames' AND e.value = ct.value
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 203
  AND ct.value > 0
```

### bitfield fill（如职业 tag 476）

tag 476（MULTIPLE_CLASSES，游戏 GAME_TAG 枚举原名）是全库**唯一**的 bitfield
类型 tag——`bitfield` 类型即专为它设立，可预见的未来也不会有第二个（用户裁决
2026-08-22；佐证：`config/tag_registry.toml` 恰 1 个 `type = "bitfield"`）。
编码：卡牌值 = Σ 2^(class_enum−1)，tag_enum 存原始枚举值（1 起，0=INVALID
占位故 SQL 需 `e.value > 0`）。实例：57580 雷诺·杰克逊 = 72 = 8+64（法师+潜行者）、
121194 = 192 = 64+128（潜行者+萨满）（2026-08-22 PG 实测）。

```sql
SELECT e.label FROM tag_enum e
WHERE e.enum_class = 'TAG_CLASS' AND e.variant = 's_classNames'
  AND e.value > 0
  AND (SELECT ct.value FROM card_tag ct
       WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 476)
      & (1 << (e.value - 1)) > 0
```

### single enum（如职业 tag 199）

```sql
SELECT COALESCE(e.label, '!UNKNOWN:' || ct.value::text)
FROM card_tag ct
LEFT JOIN tag_enum e ON e.enum_class = 'TAG_CLASS' AND e.variant = 's_classNames' AND e.value = ct.value
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 199
  AND ct.value > 0
```
