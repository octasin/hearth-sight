# Decision: tag_enum 枚举单一真相源

Status: implemented

## Problem

枚举翻译（职业/种族/稀有度/系列…）原先散存多处：tag_registry.toml
`[metadata.<key>]` 内联 value→label、`[metadata.<key>.fallback]` 存历史值、
card_race 与 set_registry 各自持 name 列、card_schema.lock.toml `[tag.enum]`
再锁一份。同一条翻译链（`s_*Names` → GLOBAL.txt）的数据四个家，新增枚举值
要改多处，漂移无失效信号。

## Decision

**tag_enum 表是所有枚举翻译的唯一权威源**（2026-07-15 定案，现状核对
2026-08-22 全绿）：`(enum_class, variant, value, label locale_text)` 三列
联合主键，管线 `game_strings.discover_maps()` 动态扫描 GameStrings.cs 的
`Map<EnumType, string>` 声明发现全部 map（零硬编码清单），enum_extractor
提取值，GLOBAL.txt 供 14 locale 翻译。非 TAG_ 枚举（FormatType、
RewardItem.UnlockableGameMode）与 TAG_* 同表平等。

**variant = 完整 `s_*Names` 变量名**（如 `s_raceNamesBattlegrounds`），
不派生缩写。一手理由（用户 2026-08-22 口述）：完整名最不易出错——任何
派生/星号约定都在赌命名规律，遇到后缀不是 Names 的变量名即破。

**fallback 链：GLOBAL.txt 翻译 → enum_name（C# 枚举名）**，绝不回退
GLOBAL_KEY——那是内部标识符，对用户无意义。

**tag_registry `[metadata]` 退化为扁平注册表**：只存 `s_*Names =
"ENUM_CLASS"` 映射；`[tags.<id>]` 的 enum_ref / bit_enum 直接等于
variant，零翻译层；管线值校验改为查 tag_enum 表。

**翻译不存两份**：消费端需要枚举名时 JOIN tag_enum 取 label。card_race
去 name 列瘦身为纯映射表 `(race_id, tag_id, sort_order)`；set_registry
去 name（7-15 定案、7-27 随 ff9fe7e 去 TOML 化落地）——系列名唯一权威在
tag_enum，set_registry 只保留分类角色（is_standard / is_wild /
release_order / aliases）。

### card_schema.lock 的兴亡（同决策连带）

lock 的存在理由（用户 2026-08-22 一手定性）：card_schema 字段定义与底层
来源（特别是 tag）会不同步，lock 强制锁 type 形成合约——registry 是现状，
lock 是已确认的合约，generator 以 lock 为准、不受 registry 漂移影响。
四节分头被吸收后本体消亡：

| lock 节 | 去向 |
|---|---|
| `[card]` 列类型 | 7-14 判"管道产出列没得改不叫锁"移除；职责归 card_registry（7-27 更名 card_asset_registry，今标记 card_asset_data 表） |
| `[set.*]` 值判决 | PG set_registry 表（ff9fe7e 去 TOML 化） |
| `[tag.enum]` | 7-15 扁平化为 `s_*Names = "ENUM_CLASS"`，今活在 tag_registry.toml `[metadata]` |
| `[tag.id.*]` | 与 tag_registry `[tags]` 本就重复，归并 |

消亡线：7-31 card_field VIEW 否决（见 2026-07-31-search-pure-exists.md）
→ 8-02 spec 归档（fdfbbe2）→ 8-03 codegen 删除（0665644）→ 8-03~19 窗口
card_schema.toml / lock 本体删除（config/ 自迁移 P2.7 才进 git，无删除
记录，L3）。机制注（agent 综合，L3）：lock 保护的是**生成物**不被输入
漂移污染；纯 EXISTS 后搜索实时读 registry 生成 SQL，不再存在可腐烂的
生成物——问题类随消费物消失，依赖性死亡而非对保护机制的否定。

### 判例：破坏性 DDL 必须放数据写入 step

card_race 管线曾把 `DROP TABLE` 放在 `step_connect()`（版本检测之前）：
幂等检测判定"已是最新"跳过时，表已被 DROP 且不回填——数据丢失。修复：
DROP/CREATE 移入 `step_write()`。规则适用于所有 TRUNCATE+INSERT 管线：
破坏性 DDL 只在确认要写数据之后执行。

## Alternatives considered

**方案 A：variant 只取主 map（每 enum_class 一行）。** 输了——BG 变体等
非主 map 需与主 map 平等存在（回填反推，一手理由未存档）。

**方案 B：每个 map 独立 enum_name。** 输了——同一 enum_class 的多
variant 结构分叉，消费端按 variant 选列，复杂度无收益（回填反推，一手
理由未存档）。

**enum_name 独立成列存储。** 输了——enum_name 仅作 locale_text 的
fallback 值填入各 locale 列，不独立存储（最终 DDL 实证）。

## Consequences

消费端翻译一律 JOIN tag_enum；新表不为同一枚举加冗余翻译列。tag_enum
TRUNCATE+INSERT 全量重建 + pipeline_meta 幂等，枚举值退役无需 fallback
存档（与旧 `[metadata.<key>.fallback]` 时代的关键差异）。

来源: _import/claude-memory/project_enum_table_unified.md
（2026-08-22 回填；现状核对=在世：tag_enum DDL、card_race 纯映射、
set_registry 无 name 列、tag_registry `[metadata]` 扁平注册表均实证）
