---
type: task
created: 2026-08-22
---
# MultiAltText type 28/33 alt-index 路径忠实度核对

## 目标

核对 Python 移植（type 28/33 的 `_get_tag(tags, 955)` 选 @ 分段）与 C# 双路径
机制的忠实度：C# EntityDef 静态路径走 `GetAltTextIndexFromGameState`（GameState
为 null 时恒返 0 → 永远选第 0 段），tag 955（USE_ALTERNATE_CARD_TEXT）属运行时
Entity 路径——Python 用 955 可能偏离 oracle 语义。

## 判据

- 用 card_text_oracle 对 type 28/33 全量挂卡跑 diff（无 C# 变更版巡检路径），
  确认 955≠0 的卡上两侧是否分歧；
- 结论落 builder_coverage.toml type 28/33 fidelity 字段（ported/simplified +
  理由 + 日期）；若判偏离且影响展示，附修正或裁决记录。

## 关联

artifacts/full_cs/CardTextBuilder.cs:29-45（基类 GetAltTextIndex，955 路）；
MultiAltTextScriptDataNumsCardTextBuilder.cs:30-74（GameState 路）；
src/pipeline/card_text/renderer/builders.py type 28/33；
tools/card_text_oracle + compare 工具。出处：收割第四批衍生发现
（_import/distill-queue.md 2026-08-22 行），用户确认无印象、值得调查。
