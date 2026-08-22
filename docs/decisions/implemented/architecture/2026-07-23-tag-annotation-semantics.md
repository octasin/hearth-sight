# Decision: tag 标注语义双裁决——type=ignored 垃圾桶与游戏值 enum 不加 UNKNOWN

Status: implemented

## Problem

同日（2026-07-23）两个标注语义问题：

1. enum 类型只对**已探明枚举**（s_*Names 覆盖：种族/职业/稀有度…）有
   意义；大量 tag 能看出枚举性质，但选项里无值可提供（不在 tag_enum
   覆盖内）——如何表达"我知道它是枚举但不追踪值"？
2. 管线从 DLL 提取的 C# enum 覆盖不了游戏里出现的所有值——直觉方案
   是加 `UNKNOWN = 0` 兜底变体？

## Decision

**type = "ignored" 垃圾桶**："我看过了，决定不管"——不限于 enum，
任何不想管的 tag 都丢进去。行为：跳过校验、状态冻结（不进 validation
target、不自动推 done/pending）、搜索无 enum_ref 自然按数值匹配、API
展示裸值。需求起源（用户一手，2026-08-22 补述）：enum 用的是已探明
枚举，还有很多 tag 虽发现是枚举但选项里不会提供值——最初想法是
"声明是枚举、子类型忽略掉"，经纠正后选了直接给个大类型 ignored 了事
——不为精细分类多造概念。

**游戏值 enum 不加 UNKNOWN 变体**：UNKNOWN 是数据缺口不是真实值，
伪装成值在三层出问题——语义（某卡 race=57 未知即 57，映射成 0 丢失
信息且 0 可能已是 INVALID）；搜索（"所有未知值"是集合非单值，否定
查询语义歧义）；验证边界（管线无法区分 unknown 值是正常还是异常）。
降级链足够：管线保留原值记日志、展示层显示原值或 `!` 标记、搜索允许
数值直查。缺口处理保留在消费层，不污染数据源。

**明确不做**（用户"不做"清单）：扩展管线自动发现新 enum 类、保留非
自动 metadata 条目、手动灌 tag_enum、tag 条目内联 values、游戏值
enum 加 UNKNOWN。

## Alternatives considered

**type = "enum" + enum_ref = "unknown"。** 每个消费 `type == "enum"`
的地方都要额外检查 `enum_ref != "unknown"`——隐性维护负担，多了个要
特殊处理的量。

**UNKNOWN = 0 兜底变体。** 见 Decision 三层论证。

**tag type 分类自己的 "unknown" 状态随之取消。** 不适用——那是项目
自己的分类体系（新 tag 默认态），非游戏数据，性质不同。

## Consequences

与 `!UNKNOWN:` sentinel 策略哲学一致：保留信息、不伪装成合法值——
sentinel 是 VIEW 输出层的标记，本裁决是从源头不打这个标记进数据。
7-23 机制符号已随搜索重构演进（当年 _TAG_ENUM_MAP 不在），语义不变。

来源: _import/claude-memory/project/project_manual_enum_annotation.md +
project_enum_no_unknown_variant.md（2026-08-22 回填，P4-②①；ignored
需求起源为用户当轮口述）
