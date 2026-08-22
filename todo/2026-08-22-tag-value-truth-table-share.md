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

判例（2026-08-22）：SQL 消费端（搜索 `_special.py`）曾第三实现——手写
标志条件 `value = 1 AND is_power_keyword = true` 出生即错（ref 侧纯引用
7224 行全部漏检），修正为读列 `value > 0` / `ref_value > 0`，见
decisions/implemented/bug-fix/2026-08-22-keyword-search-condition-drift.md
——列即共享实现的又一证据。

处置记录（2026-08-22）：tag_cards 经裁决已清为纯 origin + flags 消费端
（删 ref_value 回显 + hero power 死块，scope 行域过滤保留 flags——列
表达不了），见 decisions/implemented/architecture/2026-08-22-tag-cards-
dead-scaffold-cleanup.md。本卡执行时该文件无需再动；判据① grep 验证
口径=翻译逻辑仅存 infra 函数，tag_cards 不构成例外。

发现（2026-08-22，未处置）：api.py:192/207/209 三处 `raw.get(X).
origin_value` 直读（tag 1429 金卡 diff / 202 卡类型守卫 / 380 英雄技能）
——get_origin_tag 的内联重写，绕过 record 仿真方法；语义上均属 GetTag
消费（游戏侧 Entity.GetTag），纯引用行理论会显示游戏内不存在的对象。
L2 数据实证（全 322 版查证）：三 tag 从未出现 r=1/pk=1 行，origin ≡
value 恒成立，零行为差异——非活 bug。处置：并入本卡执行（改走
record get_tag，等价重构，无需单独立项）。
