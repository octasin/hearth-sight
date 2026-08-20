# Decision: spec↔code 新鲜度报告接入 verify_repo（W3 ⑧）

Status: implemented

## Problem

specs 覆盖率门禁只保证"每个管线 step 有 spec 文件"，不保证 spec 内容跟上代码——
改代码不同步 spec 的漂移无任何信号。pika 承诺哈希思想（内容承诺需可校验）在纯 git
仓库里的落地形态：比较两侧最后提交。

## Decision

`verify_repo.py` 新增 `check_spec_freshness`：对每个 step 比较**代码侧最后提交**（
`src/pipeline/<step>/` + 同名辅助包 `src/<step>/`，如 card_image 的 render.py/regen.py）
与 **spec 侧最后提交**（`docs/specs/pipeline/<step>/` 整目录）的 committer 时间戳，
代码晚于 spec 即列入报告。**报告非门禁**（stale 不算违规）——新鲜度是提示不是错误，
强制会造成无意义的 touch-spec 噪音提交。已知边界：未提交的工作区变更不在 git 历史里，
报告只看已提交部分。

**修正（同日首跑后）**：git log 加 `--no-merges`——首跑列出的 17 条"落后"经审计全部是
迁移时序伪信号（P2.2 absorb src 合并提交比 specs 吸收晚 22 秒，合并不是语义变更）；
排除合并后全部 step 与代码同步，报告零真实欠账。当日改代码且同提交改 spec 的
card_image/card_text 系列在修正前后均显示同步——同提交纪律被反向验证。

## Alternatives considered

**做成门禁（stale 即 FAIL）。** 会逼出为过门禁而 touch spec 的空提交；新鲜度是程度
问题不是对错问题。

**内容哈希承诺（pika 原形）。** 需要 build 时把 spec hash 烙进产物——本仓 spec 与代码
同提交纪律已覆盖同一目标，git 历史比较是零基建的近似。

**独立脚本不入 verify。** verify 是提交时刻的自然触发点（pre-commit 钩子），独立脚本
会重蹈"无调用场景的机制"（见 ⑤ decision 悬空检测判例）。

## Consequences

每次 verify 输出新鲜度清单，spec 欠账从"不可见"变"常驻可见"；治理它属于 ⑨/后续
spec 审校工作。约束: 报告粒度是 step 级（天级时间戳），不定位到具体文件/行。
