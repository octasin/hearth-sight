# Decision: MultiAltText type 28/33 alt-index 忠实度核对——955 读法本就同构，修越界 clamp 分族

Status: implemented

## Problem

todo 2026-08-22-multialttext-alt-index-fidelity：Python 移植（type 28/33）用静态
tag 955（USE_ALTERNATE_CARD_TEXT）选 @ 分段，疑与 C# 不一致——C# EntityDef 静态路径
走 `GetAltTextIndexFromGameState`（GameState null 恒返 0 → 永选段 0），tag 955 疑属
运行时 Entity 路径，Python 读 955 可能偏离 oracle/客户端语义。

## Root cause

疑虑的前提本身有偏，核对后拆成两个独立结论：

**其一：955 读法无偏离（前提修正）。** C# `GetAlternateTextSubstring` 的 EntityDef
重载**先读静态 955**（MultiAltTextScriptDataNumsCardTextBuilder.cs:71），非零直接
用作索引；为 0 才落 `GetAltTextIndexFromGameState`（GameState null → 0）。
"恒选段 0"只在静态 955=0 时成立。Python `_get_tag(tags, 955)` 与 EntityDef 重载同构。
数据侧（L2）：当前版本 type 28/33 共 3,270 卡静态 955 全 0；**全部历史版本 card_tag
中 955 非零行数 = 0**——该 tag 纯运行时，静态域读到恒 0。三方一致：Python =
oracle（同读静态 955，GameState stub 恒 null）= 客户端无对局静态路径。oracle 全量
diff（499,982 对比）type 28/33 零待裁决。

**其二：越界语义真偏差（本次修复对象）。** C# 的 @ 分段越界处理分两族：
- type 28/33（MultiAltText 家族）：`Mathf.Clamp(num, 0, len-1)` 夹到最近合法段；
- type 16（HiddenChoice）：`GetCorrectSubstring` 越界（≥段数）**返回全文**并打日志
  （HiddenChoiceCardTextBuilder.cs:6-9）。

Python 共享 helper `_select_at_segment` 实现的是 type 16 族（越界返全文），却被
28/33 复用——28/33 越界时会露出带 @ 分隔符的全文（负索引更会从尾部取段）。
当前数据下休眠（955 恒 0、type 16 的 2946/813 也全 0，108 卡零越界），属预埋偏差。

## Fix

- `builders.py` 新增 `_select_at_segment_clamped`（夹到 [0, 最后一段]），
  type 28/33 两个 builder 切换之；`_select_at_segment` 保留 type 16 族语义，
  docstring 注记两族差异防误统一。
- type 6/38 的 `_skip_at_segments` 不动：循环跳段直译 C# `GetAlternateCardText`
  （AlternateCardTextCardTextBuilder.cs:14-35），越界自然落尾段，本就忠实。
- 忠实度结论落 `config/builder_coverage.toml` type 28/33 fidelity 字段：**ported**
  （主判定，三方一致）+ 唯一不模拟分支注记——对局中
  BACON_ALT_TAVERN_SYSTEM_ACTIVE 下 EntityDef 路径取 tag 4579
  （HAS_TIMEWARPED_TAVERN_ALT_TEXT，当前仅 60216/117410 带"时空扭曲随从除外"段 1），
  静态域不可达，运行时族同 type 24/32 既判。
- 测试：`TestMultiAltSegmentClamp` 9 用例钉形状（28/33 × 段内/越上界/负/缺 tag，
  + type 16 越界返全文回归钉）。验证：pytest 全量 1192 绿（= 修前 1183 + 新增 9）；
  `compare_oracle.py` 重跑 499,982 对比 0 待裁决，type 16/28/33 行与修前逐字一致
  （clamp 修复当前数据零影响）。

## Alternatives considered

**统一 helper 为 clamp 语义（28/33 顺手改 16）。** 输给分族事实：type 16 的 C# 越界
就是返全文（带"entity does not have text"日志），统一即破坏 16 的忠实度。两族各自
对齐，helper 名字带语义后缀隔离。

**只记档不修。** 越界域当前不触发，记 simplified 也能交代；但修复成本一行 + oracle
diff 是现成零成本回归门禁（重跑验证零变化即证无副作用），留休眠偏差没有收益。

**顺带模拟 4579 分支（静态渲染段 1）。** 输给运行时族先例：该分支依赖对局态
（GameEntity 是否挂 BACON_ALT_TAVERN_SYSTEM_ACTIVE），静态卡查无从得知；与
type 24 hidden 段、type 32 BG quest 同族，展示"非对局"语义（段 0）是正确行为而非
缺陷。

## Consequences

- 未来版本若静态数据带上 955（或 16 的 2946/813）越界值，Python 自动与客户端
  同向夹段；oracle diff 若再现 28/33 待裁决差异即为新数据形态信号。
- `builder_coverage.toml` 的 fidelity 字段从 2026-08-22 全局审计粒度细化到逐 type
  带核对日期注记的形态（type 9 先例已存在，本条首次用于 ported 判定）。

来源: todo/2026-08-22-multialttext-alt-index-fidelity.md（销项）
