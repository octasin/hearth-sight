# Decision: todo 治理包落地——批次卡成文、七点接线清单、tmp_output 边界、W3.10 不做

Status: implemented

## Problem

W3 余项推进时旁生的卡治理元讨论悬置八项（②-⑨，①已随收官作废），经 agent
私有记忆退役迁出落卡待拍板。2026-08-20 用户逐项批准按建议方向整包执行。

## Decision

- **②+④ 批次卡约定成文**：todo/README.md 纪律区加用法条（强关联项共卡装编号
  清单、逐项"已落 + decision 链接"、每项一提交一 decision、全落即删、拆子卡
  JIT）——W3 余项卡的实践升格为约定。
- **⑤ glossary 扩义**：卡片词条补"批次卡"（判例锚 46570b9）；索引卡/子卡/
  按簇拆卡不立词条——①作废后无活例，死概念不定义。
- **⑥ 权限矩阵核对**：specs 行"DDL 对账（verify_repo）"与实际不符（schema
  镜像对账系独立脚本 verify_schema，PG 依赖不进提交门禁），修正；余五行无偏差。
- **⑦ 接线清单落 docs**：七点（规则文本/decision/glossary/矩阵/门禁/生成视图/
  知识路由）入 docs/AGENTS.md"约定接线"节——约定变更漏接哪点即在哪断链。
- **⑧ 区域表补行**：根 AGENTS.md 区域地图加 logs/ 与 tmp_output/；边界判据
  = **保留价值而非可再生性**（artifacts 可再生但有存档价值，tmp_output 每次
  覆盖写零保留价值），判据原文出自 todo-html-view decision。
- **⑨ 迁移计划 W3.10 明确不做**：纯结构美化带回归风险，触发器=重复实际造成
  第三起 workaround 时单开卡；计划行标注处置，W3 账面关闭。

## Alternatives considered

**③ question 卡长寿命 backlog 正位（不动）。** 保鲜门禁 6 周（删除/续命/转 lab）
已是机制，续命即合法长寿命；解锁条件（索引卡一轮/第二起托孤）均未发生；
dsh/pika 无持久 backlog 先例，自创部分保持克制。

**⑦ verify_repo 尾行提醒（不做）。** 每次 verify 打印七点清单对绝大多数运行
是常态噪音；docs/AGENTS.md 常驻加载已覆盖"接线时看清单"的场景。

**⑨ 现在做去重。** 无实际痛感支撑（无一起 workaround 归因于该重复），为美化
担回归风险不符合触发器哲学。

## Consequences

批次卡成为正式词汇（glossary 可引用）；约定变更有七点清单可依；W3 至此账面
关闭（工程 12/12 + W3.10 处置 + 治理包落档）；治理包卡完成即删。
约束: 接线清单是纪律非门禁——七点核对靠执行者自觉过一遍，机制化只在第 5 点
（可机判项）发生。
