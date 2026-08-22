# Decision: card_tag 真值表唯一读点收敛——record 切读列

Status: implemented

## Problem

GetTag 翻译真值表的「唯一合法源在哪层」（PG 列还是 Python 函数）。
7-13 裁「共享函数 A」（record 现算）的前提是双实现互验；但收敛到共享
函数后该前提自行消解——函数有 bug 两边一起错，互验名存实亡，record
现算只剩「每卡少读两列」的微利，代价却是 SQL 读列 / Python 现算两套
读法制（8-22 判例：第三消费端在两制夹缝里手写标志条件出生即错，
ref 侧 7224 行漏检；双实现历史分歧只产出错误，从未产出检测）。

## Decision

**定义与读点各自唯一（2026-08-23 用户裁决，经 PG/Py/并行三派对抗
辩论收束）**：

1. **规则唯一定义** = `src/infra/tag_values.py::compute_tag_values`
   （L1 转录：artifacts/full_cs/EntityDef.cs:327-345 +
   CardTagDbfRecord.cs:61-84 列映射；权威叙述 dbf结构.md「dll 读取语义」）；
   唯一运行调用方 = card_tag 管线写路径（物化时刻）；
2. **运行时唯一读点** = card_tag.value / ref_value 列，SQL 与 Python
   同规零例外。record 层 raw_tags 装六列，`get_tag` = value 缺行→0、
   `get_ref_tag` = ref_value NULL/缺行→0（TryGetValue 缺省 0 胶水，
   系游戏 TagMap 读侧事实非真值表）；api.py 三处 raw 直读改走
   `card.get_tag`；
3. **对账门禁** = scripts/verify_card_tag_consistency.py（DISTINCT 组合
   全集经函数直算比对；PG 依赖不进提交门禁，verify_schema 家族）；
   首跑 2026-08-23：全版本 881,633 组合 0 违规；
4. **grep 门禁** = verify_repo.py `check_tag_flag_conditions`：读路径
   出现 is_reference/is_power_keyword 条件表达式即违规（白名单=infra
   函数、对账脚本、tag_cards 行域 scope——列表达不了行域，标注语境）；
5. **规则修订纪律（2026-08-23 用户更正）** = 函数变更 = **新旧版本算法
   分界**（唯一合法场景：新版游戏反编译出 LoadTagFromDBF_SetTags 差异）。
   历史版本列保持原算法结果——那是当时游戏的真实行为，**不重算**
   （重算=把新算法强加于旧数据，历史失真）；新版本自物化起用新算法。
   届时对账门禁按分界版本化（分界前版本对旧规则核验），分界与口径随
   该次 decision 入档。转录笔误（游戏行为恒定而函数写错）系唯一例外
   ——彼时历史确为错值，重算才成立，须 L1 复核后单独裁决；
6. origin + flags 三列永存，标注/审计语境照旧并查（tag_cards、
   tag_registry、run/inspect、compare）；
7. 四组合单测锁转录保真度（tests/infra/test_tag_values.py）——唯一
   合法改写理由 = 新版游戏反编译出 LoadTagFromDBF_SetTags 差异。

## Alternatives considered

**record 现算（7-13 A 案读形态，Py/并行派主张）。** 互验论据随收敛
消解；「输入已在手零成本现算」属微利；规则修正窗口期 record 新值 vs
SQL 旧列的跨端分叉恰是要消灭的 bug 形态（读列则全体一致旧、一致新）；
仿真保真论据降级为动机叙述（游戏侧是否装载时物化缺 L1 证据）。

**砍列现算（7-13 C 案）。** SQL 消费端（keyword EXISTS 吃
idx_card_tag_v_t_v、hero/triple 视图）无处可去。

**PG generated column（7-22 否决）。** DDL 间接层装不下 L1 出处链与
四组合测试。

## Consequences

行为零变化（全版本对账 0 违规 + 全测试绿），变化全部在制度面：读路径
零翻译逻辑（判据由「一个函数两个调用点」升级，grep 可验）；r/pk 语义
「逆向推测」定性经反编译核对更正为 L1 代码事实（无文档的仅设计意图）。
约束: 单一真值表假设 C# 加载逻辑跨版本不变——36.x 反编译实证 + 322 版
数据零冲突佐证；若未来版本变体，按第 5 条做算法分界（函数版本域化 +
门禁分界核验，历史列不重算）。

来源: 三 agent 对抗辩论（PG/Py/并行三派各自诚实列敌我优缺点并提机制
改正，三派独立提出同一对账门禁即收束信号）；用户 2026-08-23 裁决。
反转 7-13 A 案读形态与 7-22「详情侧现算」定性（源定性保留），旧条目
已加交叉引用。
