---
type: task
created: 2026-08-22
---
# GetTag 等价翻译真值表收敛为单一实现

## 目标

card_tag 的 value/ref_value 翻译真值表（r/pk/origin → value/ref_value）现存
两份 Python 实现——管线 `_compute_tag_values`（写时物化）与详情页 record 层
`get_tag()/get_ref_tag()`（读时现算，C# Entity API 仿真）。抽 infra 层单一
函数，两处共同调用：形态各保留（列 vs 仿真方法），逻辑只剩一份。

## 判据

- 真值表逻辑全仓唯一（两调用点零私有实现，grep 可验）；
- 测试锁定四行真值表全组合；
- 物化列产物 vs 函数直算一致性抽验通过（既有版本数据不动）。

## 关联

src/pipeline/card_tag/main.py:9 与 src/server/api/card_details/record/card.py:
267-273（现状双实现）；真值表权威叙述见 dbf结构.md（docs/notes/）「dll 读取
语义」节；方案裁决
（共享函数 A，否决读列 B / 砍列现算 C）见
decisions/implemented/architecture/2026-07-13-source-derived-boundary.md
Consequences 节。出处置由：用户裁决立卡（有界修正）。
