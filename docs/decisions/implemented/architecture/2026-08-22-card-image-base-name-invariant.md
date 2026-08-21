# Decision: 卡图基础名恒存在优先于后缀样式语义（BG 原生卡单条渲染）

Status: implemented

## Problem

卡图文件命名有两个候选不变量，对酒馆随从牌（BG 原生非英雄，set 1453）互斥：
A）`{dbf_id}.webp` 恒存在（文件名即全库主键）；B）后缀 = 样式语义（无后缀 =
普通样式）。BG 原生卡只渲染一张，保 A 则它的基础文件内容必须是 BG 样式
（`outName` 无后缀、`useBattlegroundsStyle: true`），B 即被破坏。

## Decision

保 A 牺牲 B：BG 原生卡单条 entry，文件名普通、内容为 BG 样式渲染
（`src/card_image/entries.py` `_get_variants` 规则 2）。现状描述与
entry 对照见 `docs/specs/infra/card_image.md` 变体规则节。

## Alternatives considered

**纯后缀语义（BG 原生只产 `{dbf}_bgs.webp`）。** 否决：基础名承载整个 web 面
（各卡牌网格/详情/编辑器均按 `{dbf}.webp` 取图，哑消费端数十处），牺牲 A
意味着每个取图点长出"先判断是否 BG 原生"的分支——复杂度摊给 N 个调用点，
违背"加固源头而非每个调用点防御"；而 `_bgs` 的消费端仅 4-5 处存在性检查
（详情页变体切换）。

**双渲染（BG 原生同时产普通样式基础图 + `_bgs`）。** 否决：+5612 张
（约 18% 渲染量，GAME_TIMEOUT 是历史瓶颈），且普通样式渲染对 BG 原生卡是
无意义产物（这些卡在常规模式不存在）。**留作显式触发器**：真出现"要看 BG
原生卡普通样式"的需求（如模式对比展示）时重开，按本卡升级管线。

## Consequences

文件名不再自解释（不能从有无 `_bgs` 推断渲染样式）——补偿方式是 spec 对照
节成文，语义靠文档一句话而非文件名推断。B 从来只是非 BG 卡的局部规律，
不是全局不变量。本取舍与 card_text 预渲染同族（消费端多而哑 → 预计算赢；
对照 card_field 搜索物化否决案：正确性优先 → 纯计算赢）。

来源: 2026-08-22 用户设计讨论（收割会话），证据分级 L1（消费端 grep 计量）
