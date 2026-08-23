# Decision: card_asset_data 入口归一——缺字段按列类型置空值，弱化处理替代约束方案

Status: implemented

## Problem

card_text 消费 card_asset_data 的 m_textinhand / m_cardtextbuildertype / m_noteminiguid
三列，其 spec 声称"缺 m_textInHand 记 error"但实现是 None→{} 静默空行（战役普查暴露）。
数据实况：三列 NULL 全部住在 v1–318（旧重建脚本遗留：text 76 万 / builder type 508 万），
v319+ 现行管线零 NULL。讨论中提出三个方案：DDL 列约束 fail-closed、出口对账 NULL 计数、
入口归一。用户裁决：**弱化处理**——字符串 NULL 按 `""`、int NULL 按 `0` 处理。

## Decision

step_write 行构造时，dbf 记录缺字段（取值 None）按列类型归一：text→`""`、
int（int2/4/8）→`0`、locale_text→全空 14 空串；未知类型保守 None。替换计数按列
记入 tracker.error（尾部 summary 以退出码 2 露头，不阻断）。归一后 PG 层不再区分
"缺失"与"空值"——`builder type = 0` 本就是 default_0 真实语义、locale 全空本就是
无文本卡正常态。v1–318 存量 NULL 不回溯不重写。

## Alternatives considered

**DDL `CHECK ... NOT VALID` 约束（fail-closed）。** 声明即执法最纯形态，且 PG17+
的 partitioned NOT VALID 恰好兼容 v1–318 存量；被用户弱化裁决否——一条坏记录导致
整版导入硬失败过强，绊线信号用 error 计数即可。

**出口对账扩展 NULL 计数。** 归一落地后 NULL 恒为零，该检查永真——信号移到入口
（替换计数），出口方案自然作废。

## Consequences

断裂信号形态变化：假设登记册 A4 的守卫从"NULL 计数查询"改为"管线日志
dbf 记录缺字段条目"。未来 card_snapshot 的 JSONB 将含显式空串而非省略键（此前 None
值不进 card_dict）；server 侧无 `IS NULL` 依赖（grep 实证），recover 回写与新写入
形态一致。约束: 归一仅覆盖当前已知类型（text/int/locale_text），未来新增列类型出现
缺字段时保守写 NULL 并按未知类型处理。
