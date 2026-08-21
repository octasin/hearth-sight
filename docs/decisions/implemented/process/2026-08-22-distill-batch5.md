# Decision: distill-queue 第五批——UnityPy 实测采纳，reference 层清底

Status: implemented

## Problem

reference 层收尾：剩余 35+ 篇未裁决条目逐篇过证据，结束 reference 收割。

## Decision

- **UnityPy 纹理扫描 → 新笔记 unitypy-textures.md（实测后采纳）**：用户裁决
  "没需求也记，先实测再写"——API 四条（m_Name 在 read() 后、container key
  为 32 位 hex、data.image 出 PIL、单 bundle 通常单纹理）对 cardtexture
  bundle 活体实测全中并导出真图（512×512 RGBA）；**新发现：36.2.0 版本清零
  是全 bundle 的**（texture bundle 同样触发 fallback 警告），回填
  dbf结构.md；卡框命名规律段保留研究原样、标注未复验。
- **死因清单 33 篇一次处死**（逐条证据）：判重 specs/notes/tags_by_id/
  docs-tools 19 篇（bool_kind/order/snapshot 边界/status 枚举/in-op 语法/
  dbf结构 287/占位符裁决/tag 1199/1429/2840/2851/2859/dark_gift/hearthdb/
  hsdata/locale_to_dict 等）；stale/被取代 8 篇（调试工具重做、renderer 入
  src、oracle 取代 stubs、旧拆包链、已裁复记）；设计出局 4 篇（命名规范）。
- **reference 层清底**：39 行账面一次勾销（含前四批留档未勾的 5 行与漏勾
  1 行），冷冻区 reference 存留 42 篇全部为已裁决留档（死因/判重/否决类，
  政策性不删）。

## Alternatives considered

**UnityPy 条目按"无消费端"处死。** 否决（用户裁决）：外部工具 API 知识记录
无成本、未来素材提取直接复用——但必须实测后再写（本批执行：四条全中 +
导出真图验证）。

**死因清单不逐条给证据。** 否决：上桌规则要求死因可捞回——无证据的死等于
不可复核的放行。

## Consequences

收割进度：reference 层完成（61 活跃候选 → 13 采纳、2 转 todo、其余判重/
否决/不吸）；feedback 142 篇政策冻结、user 1 篇用户级不收、project 90 篇
decisions 回填待开（长尾卡继续挂）。累计产出：4 篇新笔记（game-strings/
keyword-text-boundaries/power-log/unitypy-textures）、6 处存量文档增强、
3 张 todo 卡（全景扫描/MultiAltText 忠实度/四列独立性）。

来源: _import/distill-queue.md 第五批两行 + INVENTORY 39 行勾账；
政策链见 2026-08-21-memory-harvest-scope.md
