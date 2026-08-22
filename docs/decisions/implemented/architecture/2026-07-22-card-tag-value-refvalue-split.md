# Decision: card_tag value/ref_value 两列拆分——GetTag 真值表物化

Status: implemented

## Problem

card_tag 原先只存 dbf 原始值（tag_value）+ r/pk 标志位，`GetTag()` 的
有效值要每个消费端自己算（`CASE WHEN is_reference AND NOT
is_power_keyword THEN 0 ELSE tag_value END`）——真值表散在各消费端
SQL 里，重复且易错。

## Decision

**八列结构**（2026-07-22 定案）：`(version_id, dbf_id, tag_id,
origin_value, is_reference, is_power_keyword, value, ref_value)`。
origin_value = tag_value 纯改名；value = `GetTag()` 物化（r=1∧pk=0 → 0，
其余 → origin）；ref_value = `GetReferencedTag()` 物化（r=1 → origin，
否则 NULL）。管线 Python 侧 INSERT 时算好写入。

**value 用 0 不用 NULL。** 游戏引擎 GetTag 缺键返回 0（TryGetValue
out 默认值），无法区分"没有这个 tag"与"值为 0"——列语义跟随游戏逻辑。

**origin + r/pk 保留三理由**：r/pk 加载行为系反编译源 L1 实证
（full_cs/EntityDef.cs:327-345；初记「逆向工程推测」系当时认知，
2026-08-23 经反编译核对更正，见
architecture/2026-08-23-tag-value-single-read-point.md），算法修订按
2026-08-23 分界纪律默认不动历史列（重算仅限转录笔误例外，见同
decision）；value=3 + ref=NULL 无法区分 r=0 普通 tag
与 r=1∧pk=0 纯引用，origin 保留区分力；三个标志列仅 12 字节/行。

**管线 Python 计算，否决 PG generated column**——DDL 少一层间接，
逻辑一眼可见，改规则重跑管线即可。

**消费端列选择准则按语境分野**：

- **GetTag 语义消费读 value / ref_value**：搜索、card_text/card_image
  渲染、change_card.json 注入（SetTag→m_tags→渲染 GetTag 同读 m_tags，
  值空间一致；r=1∧pk=0 传 value=0 正确，传 origin 反而向 m_tags 无中生
  有；全量 full_cs 审计渲染侧 GetReferencedTag 调用为 0）；record 层
  （2026-08-23 由现算切读列，读侧与 SQL 同规——见
  architecture/2026-08-23-tag-value-single-read-point.md）
- **标注与审计语境读 origin_value / 三列并查**：tag_cards 挂卡瀑布流
  的 [num] 与值筛选、tag_registry 管线值校验（不被 GetTag 的 0 掩盖
  纯引用的真实值）、run/inspect。瀑布流 [num] 显原始值是设计而非
  延迟——pk/r badge 贴卡牌右上角，map 归属信息由 badge 承载，数字层
  保持 dbf 裸值（用户 2026-08-22 定性确认）

**搜索不区分 pk/r**：简单 tag 搜索走 value 列（HasTag 语义）——
reference-only tag 搜索不命中是正确游戏行为；引用关系是文本元数据，
不属于字段搜索维度。card_count/ref_count 不分拆——统计不受 value 列
影响，值校验用 origin。

## Alternatives considered

**删 r/pk 只存 value+ref_value。** 丢原始信息，无法追溯与重算。

**PG generated column。** 管线 Python 计算更简单可见，DDL 不加间接层。

**编辑器侧也切 value（原"慢慢切"设想）。** 落地中演化为语境分野——
详情侧定型为读 origin+flags 现算（C# Entity API 仿真，本就不该读列）；
tag_cards 侧定型 origin_value（标注语境）。"全切 value"的原始设想作废。
（2026-08-23 读形态再反转：record 切读列，读侧与 SQL 同规——见
architecture/2026-08-23-tag-value-single-read-point.md；「标注审计读
origin」半边维持。）

## Consequences

真值表的 Python 双实现（管线物化 vs 详情仿真）收敛——2026-08-23 落地
并升级为 record 切读列（读路径零翻译逻辑，grep 门禁可验），见
architecture/2026-08-23-tag-value-single-read-point.md。判例：正确知识载体
迁移丢失——`ref_value >= 1` 在 7-22 codegen 时代（VIEW 载体）已是
定式，8-01 搜索重写未随迁，2026-08-22 修复（见
bug-fix/2026-08-22-keyword-search-condition-drift.md）。

来源: _import/claude-memory/project/project_card_tag_schema_value_refvalue.md
（2026-08-22 回填，P3-①；现状核对=在世：spec card_tag.md 计算规则与
迁移 SQL、八列 DDL、tag_cards origin_value、record 层仿真均实证）
