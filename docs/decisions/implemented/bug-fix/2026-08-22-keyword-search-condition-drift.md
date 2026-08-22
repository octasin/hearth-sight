# Decision: 搜索关键字条件读错列——对齐 has_tag / has_ref_tag

Status: implemented

## Problem

搜索的 `关键字:` / `引用关键字:` 两个 special 字段查出的卡牌集合与详情
面板显示的关键字不一致：卡牌详情页标着"发现"等关键字，`关键字:发现`
却搜不到；纯引用（效果文本提及但不具有）几乎整体搜不出来。两个消费端
对同一概念用了不同条件。

## Root cause

special.keywords / special.ref_keywords 的 EXISTS 条件在 2026-08-01 搜索
模块拆分（f281da6）时写成 `value = 1 AND 标志 = true`，**出生即错**——
card_tag 列重构（tag_value → origin_value/value/ref_value，7-22，5fab0d8）
早于它，`value` 列自诞生起就是 GetTag 真值表物化（r=1∧pk=0 → 0）：

- keywords 侧 `is_power_keyword = true` 把 (r=0, pk=0) 行整体排除——
  2063 行（发现 tag 415 计 539 张卡、BG 关键字族），详情面板显示关键字
  但 `关键字:` 搜索不可见；
- ref 侧读错列：value 对纯引用行 (r=1, pk=0) 恒为 0，`引用关键字:`
  只命中 r=1∧pk=1 的 644 行，**7224 行纯引用（该字段的主体语义）全部
  漏检**；
- `= 1` 本身也不对：value 可 >1，语义仅排除 0。

用户裁决（2026-08-22）：「value = 1 AND is_power_keyword = true 这个
条件在任何时候都是错误的」；正确定性：keyword 条件就是 `has_tag`，
ref_keyword 条件就是 `has_ref_tag`。SQL 层零测试（仅 parser 有）是漏网
原因。更精确的成因：`ref_value >= 1` 的正确形态在 7-22 codegen 时代
（VIEW 载体）已是定式——8-01 搜索模块重写时未随迁，**正确知识的载体
迁移丢失**（史实出处 project_card_tag_schema_value_refvalue.md，
decision 2026-07-22-card-tag-value-refvalue-split.md 回填时发现）。

## Fix

读物化真值表列，弃手写标志条件：keywords → `value > 0`；ref_keywords →
`ref_value > 0`。与详情面板 `has_tag` / `has_ref_tag`
（record/card.py `get_tag` / `get_ref_tag`）同真值表字面镜像。
SQL 层回归测试 +3（tests/search/test_sql_builder.py）。

## Alternatives considered

**保留标志条件形态 `(NOT r OR pk) AND value > 0`。** 冗余——value 列已
蕴含标志条件；ref 侧也无对应简洁式（`r AND origin > 0` 要读两列）。
真值表的多消费端应读列，不应各自手写标志条件。

**写 `>= 1`。** 整数下与 `> 0` 等价；取字面镜像 has_tag
（`get_tag() > 0`）的 `> 0` 形式。

## Consequences

搜索结果集会变大（纳入既往漏检行）——修复而非回归。判例：真值表第三
消费端（SQL）私有重写标志条件即翻车，已并入
todo/2026-08-22-tag-value-truth-table-share.md 的收敛论证——列即共享实现。

来源: _import/claude-memory/project_keyword_field_split.md 现状核对发现
（P2-③；双 set 语义本体判重 specials.md，2026-07-14 用户纠正史由本
decision 的 Root cause 承载）
