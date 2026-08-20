# Decision: regen 产运行摘要入 runs/ 同档案 + 核心一致性守卫 + NameError 修复（W3 ⑥）

Status: implemented

## Problem

三件：①regen 直写 current/ 不产运行摘要——runs/ 档案（日志三分 decision 建立）漏掉 regen
调用，"哪次 regen 渲了哪些卡、缺了哪些"只存在于轮转的过程日志里。②regen 从不核对**本机
游戏核心**与 PG 版本行的一致性——游戏静默更新而 version 管线未跑时，regen 会把新核心的
图烙进旧版本名下，且直写 current/ 无其他防线。③相邻真 bug：`regenerate()` 渲染完成后日志
引用 `result.collected` 而函数内变量是 `total`——NameError，手动 regen 会在渲染完成后、
staging→current 搬运前崩溃；1212 条全绿说明该函数本体零覆盖。

## Decision

- **摘要**：与管线摘要同档案同格式 `runs/<version>_<run>.toml`，`scope = "regen"` 区分；
  regen 特有字段 requested / skipped（PG 未找到的）/ moved；run_id 在 regenerate() 生成并
  贯穿传给 run_render_loop——取证目录与摘要的 evidence_dir 共用同一 run_id。
- **核心一致性守卫**：`_get_current_version` 取 (id, version_name, core_hash) 三元组；
  regen 计算**活体** core_hash（`src.infra.core_hash`）与版本行比对，不一致即 fatal
  （提示先跑 version 管线）。core_hash 的语义就是防"版本号一致但核心不同"（version 表
  唯一键 = version_name + core_hash）——regen 直写 current/，恰是最需要这道守卫的入口。
  摘要记录版本行 core_hash（守卫保证其等于活体值），并传给渲染循环替代原 None。
- **测试**：regenerate() 全链路 happy path（外部依赖全 mock，此前零覆盖）+ 核心不一致
  fatal 两条新增，钉住渲染→搬图→摘要与 NameError 修复。

## Alternatives considered

**摘要省略 core_hash 键（本 decision 初稿）。** 被用户纠正：core_hash 不是 scope 概念的
附属品而是核心指纹；regen 场景它恰有实义（见守卫）。

**core_hash 置空串。** TOML 无 null 的机械 workaround，空串假装有值。

**regen 摘要独立目录（runs/regen/）。** 同一活动两处档案，查历史翻两处；scope 字段足够。

**只修 NameError 不加摘要。** ⑥ 本体就是要摘要；不带测试的修复会再次静默腐烂。

## Consequences

runs/ 覆盖全部三种渲染入口（全量/增量/regen）；regen 失败也有版本+run 寻址的取证可引用
（与 ⑤ evidence 字段闭环）；"游戏更新未跑 version 管线"这一漂移在 regen 入口被显式拦截。
约束: 摘要 core_hash 在守卫通过后写入，恒等于活体核心；regenerate() 失败路径（fatal 中途
退出）不产摘要，与管线行为一致。
