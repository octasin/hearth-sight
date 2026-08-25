# Decision: compare 瀑布流展示形态 = 桶的纯函数（规则增删不再并排）

Status: implemented

## Problem

compare 瀑布流的并排开关是 `diff != null`（app.js renderCell）——两边物理存在即并排。规则增删（逻辑增删：两边物理存在、因视图可见性翻转进出桶）恒并排两张图，带来两个问题：

1. 卡面无变化时并排零信息（两张同渲染图占双宽）。
2. 最常见形态比冗余更糟：视图定义变化（`card_views.toml` 改条件）导致的规则增删卡数据零变化，管线侧 `previous/` 落图口径（`detect_changes` 数据变化判定 + 物理删除，scope.py/main.py）不含它们——视图是 config 层概念，管线不可见。并排实际渲染为"一张图 + 文字占位"的破相形态。

## Decision

瀑布流展示形态是桶的纯函数（用户裁决 2026-08-25）：

| 桶 | 展示 |
|----|------|
| `added` | 单 `current` 图（物理/规则新增统一） |
| `removed` | 单 `previous` 图全灰（物理/规则移除统一） |
| `modified` | 并排 `previous`（旧角标）+ `current`，cell 级「新」徽章标新侧 |
| `unchanged` | 单 `current` 图 |

- cell 级「新」徽章从 `diff != null` 收紧为仅 `modified` 并排对。
- removed 无旧图回退：`previous/` 缺失且精算 diff 四段全空（数据零变化 ⇒ 两图必然同渲染）时回退 `current` 图灰度；diff 非空且无旧图落文字占位。
- API 契约不变：规则增删照常套精算 diff（表格模式 `diff_html` 仍是完整信息源），`diff = null` 的语义（无两版可比 / unchanged）不动。

## Alternatives considered

**保持现状（`diff != null` 即并排）**：开关语义是"物理存在两侧"而非"有可看的变化"，与展示目的错位；规则增删大量并排同渲染双图，视图定义变化场景破相（图 + 文字占位）。

**按精算 diff 内容判定并排（四段有内容 → 并排）**：能在瀑布流保留"规则增删伴随改面"case 的一瞥展示，但展示形态从此依赖桶内第二个正交轴（变/不变），同一「新增」徽章的卡两种长相；进一步精细到"哪类变化影响卡面"（tag 面板/变体）无可靠判据，误判即静默丢信息。被桶纯函数方案取代：展示语法跟随分桶语法，改面信息收敛到表格模式与单卡详情。

**后端把空 diff 折叠成 `null` 配合前端判定**：会让 `diff = null` 同时承载两种含义（无两版可比 / 有两版但无变化），破坏 API 契约语义；展示决策留在前端 renderCell 一处即可。

## Consequences

瀑布流失去规则增删桶的"改面一瞥"（bucket 由可见性定，不由变/不变定——同版既进视图又被改面的卡落增删桶，改面不再并排展示）；表格模式 `diff_html` 与单卡详情仍完整承载该信息。removed 无旧图且 diff 非空的卡（枚举与管线落图口径错位：set 变化 / builder type 变化 / `export_text` 未变的 text 变化）落文字占位——该口径错位是独立遗留缺口，不属本决策修复范围。

约束: previous 缺失回退 current 仅在 diff 四段全空时启用——非空时 current 不是旧侧的忠实渲染，不可回退。
