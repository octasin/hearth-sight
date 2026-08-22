# Decision: project 回填第二批（P2）——tag 注册表核心族 + 收割账面制度化

Status: implemented

## Problem

P1 后 project 回填余量 131 篇（压缩事故暴露的口径混乱需先治）。
第二批选 tag 注册表核心族四篇；同时本批开场上演了上下文压缩丢叙事
信息的事故，暴露收割状态依赖会话记忆的脆弱性。

## Decision

**先治账后干活：收割状态进文件，不进会话记忆。** INVENTORY 414 条 ×
冷冻拷贝 × 原始目录三方核对定档（零差错：每笔删除有勾选+队列行；
415 = 414 + MEMORY.md），`_import/README.md` 新增「当前账面」块
（分层数字表 + 记账约定：删源只删冷冻拷贝、勾选=已裁决可留可删），
注明"从此块读取，勿凭会话记忆"；顺带修 INVENTORY 第 313 行笔误
（`INVENTORY.md` → `MEMORY.md`）。

**四篇裁决**（P1 三步核对法沿用）：

1. tag_registry 类型标注=解释层 → spec「type 标注的性质」节 + 顺带修
   spec 两处枚举统一前陈残留（48b50e9）
2. tag_enum 单一真相源（2026-07-15）→ decision 回填，含 card_schema.lock
   兴亡四节吸收表与 DDL 顺序判例（48b50e9）
3. keyword 双 set 语义 → 判重（specials.md 已覆盖）；**现状核对抓出
   出生即错的生产 bug**——搜索 `value = 1 AND 标志=true` 漏检 7224 行
   纯引用 + 排除 2063 行具有行，修复与档案见
   2026-08-22-keyword-search-condition-drift.md（b3d7969）
4. registry 编辑器三定案（2026-07-26）→ decision 回填 + toml_store
   spec 管线边界节（本提交）

**判例：grep 零命中 ≠ 系统死——先查更名血脉。** ①的 card_registry
半边初判"系统退役"是错的：agent 用字面 `card_registry` 检索，漏掉
7-27 更名的 `card_asset_registry`（3ee9934）；用户纠错后考古补全血脉
（card_asset_data DDL 列=字段名小写实证）。

## Alternatives considered

**账面维持会话记忆口径（压缩摘要数字）。** 压缩实测丢口径（"余 86 篇"
实为 131）——依赖摘要即依赖易腐叙事；文件账面一次核对永久可读。

## Consequences

P2 收批后余量 135 篇（project/ 子目录 88 + 根散篇 project_* 39 + 根散篇
无前缀 8）。收割工程首次从 memory 现状核对直接产出生产 bug 修复
（③）——回填不是纯档案工作，是对现状的审计。

来源: docs/_import/distill-queue.md P2 各行（完整裁决记录）
