# Decision: card_text 渲染忠实度修复（type 13 截断 / $$ 双标记）与三输出排版标记规范

Status: implemented

## Problem

oracle diff（decisions/…/2026-08-21-card-text-oracle-promote.md）暴露两处 port 真缺陷与
一类分层错误：(a) type 13 法术玉石全族升级条件**重复两遍**入库——raw 的 @ 后本就带条件
文本，port 替换 @ 不截断后文；(b) `$$15` 双标记 port 只剥一个 `$`（zhCN 判例 dbf 71274）；
(c) `[x][b][d]/_` 排版标记处理无分层：`[x]` 被无条件剥（export 也丢，注入卡图失去游戏
排版），`[b]/[d]/_` 全透传（web 显示带字面标记，thTH 19k/deDE 851/ruRU 49）。

## Decision

1. **type 13**：截断 @ 后文再替换（镜像 C# `Substring(0, idx+1) + Replace` 语义）
2. **$$ 双标记**：`strip_bonus_markers` 正则 `[$#]` → `[$#]+`（连续标记吞噬，C# 逐字符
   消费语义）；`${0}`/`$@`/`#{N}` 标记-花括线族**不在此列**——各需独立显示真值裁决
   （审计清单，18.5k+3.8k+1.6k 处）
3. **三输出分叉**（main._render_one）：`common_pipeline` 不再剥 `[x]`（builder 层镜像
   C# TransformCardText）；`export_text` 保留全部标记（注入引擎后正常消费）；
   html/plain 走 `strip_layout_markers`（剥 [x][b][d]、`_` 转空格）。标记语义实证见
   notes/ubertext-layout-markers.md
4. 已裁决刻意行为保留不变：占位符「」（显式替换效果，前身 {} 转义史）、31/41/36 泛称、
   9/18/24/32 Entity 模拟、43 恒 DEFAULT、语言规则取首项（裁决注册表全量见
   scripts/compare_oracle.py）

zhCN 影响面：type 13 玉石族 20 张 + `$$`/`[x]`/`_` 各 1-2 张 = 26 张入卡图修复队列
（regeneration_queue.toml，下次 card_image 管线定向重渲）；zhCN 无 `[b]/[d]`，web 显示
变化集中在非中文 locale。

## Alternatives considered

**顺带修 `${0}`/`#{N}` 族（`(\d*)` 空匹配）。** 数据说服放弃：18k+ 大族各有显示真值问题
（C# 静态吞标记+花括线产 `0}` 噪声，port 保留 `${0}` 也不对——真值在实体路径替换），
每族需独立裁决，不顺手改。

**export 也剥 [x]（维持现状）。** 注入文本失去游戏手工断行——标记语义实证后此为反向
错误；卡图渲染本就走引擎，保留才还原游戏排版。

## Consequences

v322 已重渲（35,713 行，0 错误）；oracle 复核待裁决 366→84。卡图 26 张待定向重渲
（修复队列已写）。首渲撞内存损坏事件（pg-pitfalls 事件协议）落一坏堆块——因整分区
写于损坏活跃期（合法 checksum 的坏内容不可检测），处置 = 删 card_text_v322 +
card_snapshot_v322 两分区全量重建（含快照 recover 重建），detoast 复扫三表零坏。
约束: `${0}`/`$@`/`#{N}`/deDE `|N` 族留审计清单，勿混入本修复语义。
