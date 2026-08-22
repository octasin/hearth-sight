# Decision: tag_cards 死脚手架清理——hero power 块与 ref_value 回显删除

Status: implemented

## Problem

tag_cards 端点（`/api/tags/{id}/cards`）携带两块无人消费的残留：①主查询
SELECT `ct.ref_value` 并回显到响应；②hero power 块——tag 380 查询
（与搜索页 `search.py` hero 视图逐字同形的复制脚手架）→
`hero_power_dbf_id` / `hero_power_has_image` 响应字段。死证据（2026-08-22
核实）：前端 editor-cards.js 对这些字段零引用；该端点唯一 fetch 站点就是
editor-cards.js；tests/scripts 零引用；git 吸收历史对 `src/web/tags/`
做 `-S hero_power` 零命中。

用户记忆修正（2026-08-22）：hero+英雄技能那种卡牌显示**在无 git 时代
存在过**——tags 页重做时未随迁，后端脚手架留存至今。不是"出生即死"，
是"特性已弃、管线残留"。

## Decision

删除上述两块（tag_cards.py）：SELECT 与响应去掉 ref_value；删 tag 380
查询、hp_map、`hero_power_dbf_id` / `hero_power_has_image` 及二次加工
两行。文件自此纯 origin + flags——值展示/值筛选/值分布/趋势全链路
origin_value（7-22 语境分野的标注语境侧，本就是设计定型），行域过滤用
flags，无任何翻译列读法。

"英雄+英雄技能"显示本体在**搜索 cards 页**存活（hero 视图，
`app.js` 画技能图标 + `search.py` hero_power_map 读 value 列，GetTag
语义），与本次清理无关。

## Alternatives considered

**保留字段备用。** 死契约面会诱导后来者以为字段在维护（如基于
`hero_power_has_image` 搭 UI）——无人消费的证据已核实，删了干净；
真需要时搜索页同形查询三行可复。

**顺带清理 card_text_debug.py 同款字段（199-203）。** 当时不裁（2026-08-23
已了结）：该端点有页面消费（web/editors/card_text.html 走连字符路由
`/api/card-text-debug/*`，首查按模块名下划线形态 grep 漏检），但页面
对 hero_power 两字段零消费——死块成立，已随改名清理（模块→
server/api/card_text.py、路由去 debug、死字段删，见 2026-08-23 提交）。

## Consequences

响应契约收窄三字段（ref_value / hero_power_dbf_id /
hero_power_has_image），消费面 2026-08-22 已验证为零；真值表收敛卡
（todo/2026-08-22-tag-value-truth-table-share.md）中 tag_cards 从
"手写标志条件边界悬案"降级为 origin 消费端，文件退出该卡执行范围。

（card_text_debug 同款字段原列不适用，2026-08-23 经用户裁决清理并随端点
改名 card_text——前提更正与处置见 Alternatives 末段。）
