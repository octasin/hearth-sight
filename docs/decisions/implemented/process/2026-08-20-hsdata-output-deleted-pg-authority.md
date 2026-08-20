# Decision: hsdata-output 7 个 TOML 删除——PG 为唯一数据权威，Q2 关闭

Status: implemented

## Problem

迁移残余开放问题 Q2：`lab/hsdata-output/`（现冷冻于 `docs/_import/lab-old/`，**不进 git，
删除无 git 兜底**）的 7 个数据 TOML 共约 11MB（versions / dbfid2guid / guid2dbfid /
guid_history / resolutions / survey_non_int_tags / builder_types），合库（2026-07-25 三阶段，
入 public）已消费——留档进 docs 还是删除？

## Decision

删除（2026-08-20，用户拍板）。删除前逐项核实：

- **数据已在 PG**：version 322 行（v1 `1.0.0.3140` 起，318 来自 hsdata + 4 个合库后管线新增）；
  card_tag 32,495,173 行；card_asset_data/card_set/card_snapshot/card_tag/card_text 五套
  按版本分区表齐全；v1 分区 GUID 列 681/681 全填充（dbfid2guid / guid2dbfid / guid_history
  三映射均可由分区表 m_id ↔ m_noteminiguid 跨版本联查重deriv）。
- **builder_types.toml 本身就是从 PG 抽的**（extract_builder_types.py 读 public.card_text
  最新版 text_builder_type 做快照，即"方案 D 借 builder type"的输入）——重生于 PG 母本。
- **survey_non_int_tags.toml 的结论**（10 个非 Int tag、locale 覆盖分布）已蒸馏在
  hsdata-plan 计划文档的表格里，随 P4 收割进 notes。
- **生产零引用**：src/ scripts/ config/ sql/ grep 零命中；引用方只有已删的 Q2 问题卡。
- **原始源头仍在**：docs/tools/hsdata 只读克隆保留，最坏情况全量重derive 仍可能。

问题卡 2026-08-19-q-hsdata-output.md 随本决定关闭删除（完成即删）。

## Alternatives considered

**留档进 docs/game。** 其定性是游戏数据只读快照（由 backups/<版本> 派生），这批 TOML 是
合库中间产物而非游戏版本快照；且数据母本与源头两兜皆在，归档无增量价值。

**留到 P4 长尾蒸馏时一并处理（卡片原解锁条件）。** 可以，但无收益——三项核实（PG 在库、
零引用、源头在）今天已做齐，拖着只占冷冻区；用户拍板提前关闭。

**只删 6 个、留 resolutions.toml（68 处 GUID 冲突裁决明细）。** 裁决结果已烙进 PG 数据，
明细属 import 期过程档案；见 Consequences 的不适用范围标注。

## Consequences

- hsdata 合库的全部数据结论此后只问 PG；_import 冷冻区少 11MB。
- hsdata-plan / hsdata-research / hsdata-scripts 不受本次影响，仍等 P4 蒸馏。
- 不适用范围: "resolutions 的 68 处冲突及别名明细不重生于 PG"——若未来需要别名考证，
  重derive 路径是 docs/tools/hsdata 原始 XML + 重写冲突分析（脚本随 P4 蒸馏后需重写）；
  当前项目（按版本查卡/diff/标注）无此消费方。
