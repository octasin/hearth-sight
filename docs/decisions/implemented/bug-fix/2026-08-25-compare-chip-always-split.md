# Decision: compare chip 列恒拆灰/正常双格——变化判据落在了展示 HTML 上

Status: implemented

## Problem

compare 表格所有 chip 列（类型/稀有度/职业/种族/法术派系等）对未变化的卡也恒渲染
"灰 from + 正常 to"双格，读作"随从→随从"式假变化（用户报 #120074 布洛克斯加行；
真库 60 行抽样 128 对相等 chip、0 对真变化——几乎每个 chip 格都在演无变化之变）。

## Root cause

两层：表层是前端 split 分支恒拆双格（spec 既有"未变化显示 to 值"规则未覆盖 chip
分支）；根本层是**变化判据只可能落在 chip 化后的展示 HTML 上**——HTML 等值依赖
builder 输出逐字节稳定，样式层任何调整（class 名/属性/顺序）都会把未变化误报成
变化（用户定性 2026-08-25："比较发生在 chip 化以后，chip 套的壳影响了判断"）。

## Fix

**先比 raw 再套壳**（与 dark_gift `turn_range` 同一元数据模式）：

- build 行附 `K_raw` 原始值（`all_cards` 五 chip 列接线：card_type/rarity/spell_school
  为单 tag 值；class 为 `(域, 值)` 元组——multi-class 位掩码与单职业值数值可撞域；
  race 为排序 id 列表且与展示对齐——无 label 不产 chip 不进 raw）。
- compare chip 分支按 raw 定 `changed`，输出 `{from, to, changed}`；未接线视图回退
  HTML 等值（builder 确定输出 ⇒ 与 raw 等值等价），分批接线。
- 前端按标志渲染三形态：变化拆灰/正常双格；未变化/新增合并单格（colspan=2）显
  to chip；移除/属性消失合并单格显灰 from chip。
- **纯值变化的 chip 化**（2026-08-25 用户追加裁决）：chip 列的值不是 HTML 时（如
  酒馆份数的数字），变化不拆灰/正常裸数字格——服务端包红/绿 diff chip 对放 to 侧，
  前端落合并单格（避开 from 侧灰化滤镜吃掉绿 chip）。值本身已是 chip HTML 则沿用拆格。

真库验收：321→v322 前 60 行（dbf 降序）五 chip 列 changed 全部 False（此前 128 对
相等 chip 全拆双格）；search 路径 chip 渲染不受影响。

## Alternatives considered

**前端 HTML 字符串等值判定**：零后端改动，但判据仍在展示层——正是本决策认定的
根因，否决。

**后端 raw 缺失时输出空 from 格**：留空格的视觉缓解，不解决判据分层，且未变化
双格噪音仍在。

## Consequences

`K_raw` 随 search 响应透传（不消费，约百字节/行）；其余视图 chip 列暂走 HTML 等值
回退，接线随接触面渐进。
约束: race_raw 与展示对齐——枚举缺 label 的种族 id 变化不产 chip 也不触发拆格。
