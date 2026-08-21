# Decision: distill-queue 首批执行——9 候选逐条裁决，5 采纳 2 判重 1 否决

Status: implemented

## Problem

收割政策（2026-08-21 记忆收割范围裁决）定后队列空置，需首批执行验证
"agent 提候选+佐证、用户逐批裁决"的交叉验证流程是否可运转。

## Decision

从 claude-memory reference 类提 9 条候选（每条强制独立佐证列），用户逐条
裁决，结果与提升去向：

- **采纳 5**：tag 476 bitfield（→ tag_enum spec 补例+唯一性）；Strings 家族
  （→ 新笔记 game-strings.md，GLOBAL/GAMEPLAY/GLUE 作用域实测）；card_text
  修复原则（用户改写为"raw 是唯一源、衍生列禁互推"→ card_text spec 新段，
  连带删除从 html 重建的过时错误脚本 fix_plain_text.py）；dbf Unity6 头清零
  （→ dbf结构.md，用户补正后按证据分层：官方 36.2 补丁说明实锤引擎升级、
  Unity 6 系群友转述、36.2.0 引入系 backups 四快照实测）；.NET 四文件
  （用户裁决最小落地 → tools/build.py DEPLOY_UNITS 注释）；PG SERIAL 脱同步
  （→ pg-pitfalls，用户补最高危流程"撤销重导手插原 id"）。
- **判重 2**：HasTag>0（dbf结构.md:287 原已覆盖且更完整）；卡图变体命名
  （specs 原已覆盖含触发矩阵；后续用户要求补写"变体↔change_card.json 对照"
  节，属 specs 补写非 memory 增量）。
- **否决 1**：分区表 information_schema 列重复——双子主张 PG 18 沙箱复现
  失败，本仓"57/29"佐证实为跨 schema 污染误诊；真知识换装（查询必须带
  table_schema 限定）入 pg-pitfalls。
- **判重未进队列 1**：DATABASE_ID tag 327（tags_by_id 已有）。

非收割副产物（同会话用户发起）：卡图基础名不变量 decision（BG 原生卡单条
渲染的取舍入档）；card_text 四列独立性评估 todo 卡（触发器克制）；库卫生
——test_restore 残留 schema 整体清除，全库扫描干净（15 父表/99 分区×5/
函数零差异/无孤儿序列）。

## Alternatives considered

**按 memory 原文照单提升。** 否决：判重 2 条证明 specs/notes 覆盖度高于
预期，须逐条对照定义性文本；否决 1 条证明自述佐证可误诊（agent 自己的
"L2 实测"也曾把跨 schema 污染当成机制验证）。

**一次性批量采纳高佐证条目。** 否决：逐条对话裁决产出了 6 处增量修正
（bitfield 唯一性、Unity6 来源分层、修复原则改写、撤销重导流程、BG 原生
命名修正、对照节诉求）——批量采纳会全部丢失。

## Consequences

流程验证可运转：佐证列真实拦脏（1 否决+1 误诊自纠），用户逐条裁决的
对话本身是增量的主要来源。代价是每条约一轮对话，收割节奏受限——长尾
411 篇按此节奏属多年尺度，与长尾卡"无期限渐进"定性一致。经验固化：
候选提交前先对照 specs 定义性文本（判重 2 条的共同缺口）。

来源: _import/distill-queue.md（裁决记录全量在队列）；政策见
decisions/implemented/process/2026-08-21-memory-harvest-scope.md
