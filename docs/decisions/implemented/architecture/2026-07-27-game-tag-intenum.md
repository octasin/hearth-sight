# Decision: game_tag IntEnum 常量注册——集中、CapWords、动态推导反硬编码

Status: implemented

## Problem

tag ID / card type / set ID 常量散装硬编码在多个文件（record/stats/
identity 各自的 `COST = 48`、`CLASS = 199`、`_SECONDARY_RACE_FIRST/
LAST/PREFIX` 范围常量），重复定义且第二种族范围靠硬编码区间+名字
前缀截取。

## Decision

**Python `IntEnum` 一个文件**（`src/server/infra/game_tag.py`）：
`GameTag`（tag ID）/ `CardType`（CARDTYPE 值）/ `CardSet`（well-known
系列 ID）三类。IntEnum 自带双向查找（`GameTag.COST → 48` /
`GameTag(48)`）且可直接当 int 用。

**类名 CapWords 遵循 PEP 8**（用户裁决）——最初用 `GAME_TAG` 全大写
匹配 C# 枚举，用户要求遵循 Python 规范（linter N801），弃 C# 风格。

**_SECONDARY_RACE_* 硬编码范围删除**（用户裁决，原话"这个理论上
不应该要"）——范围边界不该硬编码，从 tag_registry 动态推导。
race_chip 随之重写：统一收集主种族与第二种族，按 card_race 的
sort_order 统一排序、不区分"主/副"两段——游戏层面的主副分离只是
兼容性设计，展示层统一处理。

**card_race infra 缓存模块**（`src/server/infra/card_race.py`）：
CardRace 类缓存 PG card_race 表，entries() 按 sort_order 排序、
tag_to_race() 反查，种族名走 tag_enum.labels("s_raceNames")。

## Alternatives considered

**模块级常量。** 无反向查找，散装重复照旧。

**类名沿用 C# 全大写。** 用户否决——宿主语言规范优先于源语言惯例。

**硬编码第二种族区间+前缀截取。** 用户否决——数据驱动的范围不该
镜像进代码常量，tag_registry 已是权威。

## Consequences

identity/stats/record 本地常量与 `_val()`/`_get_tag()` 私有助手全清，
统一 `card.get_tag(GameTag.X)` / `card.has_tag()`；新常量只进
game_tag.py。

来源: _import/claude-memory/project/project_game_tag_constants_registry.md
（2026-08-22 回填，P4-②③；现状核对=在世：src/server/infra/game_tag.py
+ card_race.py，race_chip 统一排序在世）
