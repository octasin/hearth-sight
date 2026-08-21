# Decision: project 回填第一批——三步核对法立型，3 条回填 2 卡衍生

Status: implemented

## Problem

project/ 90 篇 decisions 回填开工。与 reference 收割不同类：条目是历史决策
记述，需要①现状核对（描述的架构今天还在）②记述核实（用户认历史）③效力
核对（决策今天是否仍成立）。

## Decision

P1 三条回填 + 两张卡衍生：

- **① 2026-07-31 纯 EXISTS 终决**（2026-07-31-search-pure-exists.md）：
  现状核对全过（EXISTS 满盘/pg_matviews=0/无 card_field VIEW/spec 一致）；
  用户确认记述+补一手理由（维护难度没啃下来、数据大不好分区）；card_field
  家族 8 文件同批收尾——view_historical 总档补**两阶段否决时间线**（7-26
  物化死→降级 VIEW→7-31 死）与中间辩论节点；boolean_sources 组合规则
  （每 entry 独立 EXISTS + card_tag 一行单 tag_id 的 WHY）补入 sql_builder
  spec（原为空白）。
- **② 2026-07-30 两遍解析 + lark 否决**（2026-07-30-search-two-pass-no-lark.md）：
  用户**修正 lark 否决理由为一手版本**（文法表达不出左值→右值类型依赖 +
  两遍后压力骤降；lark 本身好评可惜用不上）——旧记忆"要预处理不如不要
  lark"系转述失真，decision 中显式弃用。**记述核实环节的价值判例**：AI
  转述的否决理由≠用户当年真实思路。
- **③ 2026-07-13 源/衍不共表**（2026-07-13-source-derived-boundary.md）：
  效力核对=在世（逐表扫：强衍生层全独立；card_tag 行内确定性翻译经判据
  三问豁免）；指称改写到 card_asset_data 时代。
- 衍生两卡：hop 语法按本意模型收口（讨论产出：左值/右值 glossary 词条 +
  condition.md 记法债务两条——箭头对称妥协、嵌套实现 vs 用户本意模型
  「card_id->某属性:具体内容」的漂移）；GetTag 真值表收敛单一实现（双实现
  张力在 ③ 效力核对中发现，方案 A 共享函数已裁，B 读列/C 砍列否决）。

## Alternatives considered

**沿用 reference 上桌格式。** 部分沿（预筛/认知陈述/问您前置），内核换为
三步核对——project 条目没有"佐证列"问题，有的是"历史真伪+现世效力"问题。

**③ 回填为被取代历史。** 否决（用户核对后倾向在世）：card_text 仍独立
说明原则事实上被执行；card_raw 退役改写指称即可，原则本身未随架构死。

## Consequences

三步核对法固化为 project 回填标准流程；表述性失真（lark 理由）证明记述
核实不可省。左值/右值词条顺带补了 glossary 真空白。回填的 decision 按原
裁决日期命名（路径即元数据含历史日期）。

来源: _import/distill-queue.md P1 三行 + 会话衍生行；政策链见
2026-08-21-memory-harvest-scope.md
