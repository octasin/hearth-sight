# Decision: compare 页卡牌可点击进详情（左右键与 cards 页同构）

Status: implemented

## Problem

compare 页（瀑布流与表格）此前没有任何点击导航——看到变更卡后无法下钻单卡详情，
只能手动拼 dbf 去 detail 页。cards 页已有成熟交互：左键页内 `CardDrawer` 抽屉快览（带版本参数），
右键新标签页开 `/web/detail/index.html?dbf=` 完整详情。

## Decision

compare 页两模式接入与 cards 同构的左右键交互：

- 瀑布流：`CardGrid` 的 `onClick` / `onContextMenu` 回调（组件本就支持，compare 此前未传）。
- 表格：行 `data-dbf-id` + 容器级委托（与 cards 表格一致）；API 表格行新增 `bucket` 元字段供行点击判定（列渲染由 `columns` 驱动，不消费它）。
- 抽屉版本按桶选侧：`removed` → `from` 版本，其余 → `to` 版本。物理移除卡在 `to` 版本无数据，
  传 `to` 会开出空抽屉；规则移除卡虽在 `to` 侧有数据，但桶语义是"看旧侧"，与瀑布流展示旧图灰度一致。
- 页面接入 `CardDrawer` + `CardDetail` 依赖（drawer DOM、card_drawer/detail 系列 css 与 js，组合照抄 cards 页）。

## Alternatives considered

**抽屉恒传 `to` 版本（与 cards 单版本语义对齐）**：物理移除的卡 `to` 侧无 `card_asset_data` 行，抽屉请求数据为空——removed 恰是最需要看详情的桶，不可接受。

**抽屉不传版本（默认最新）**：与 cards 行为漂移（cards 抽屉跟随版本选择器），且同上对物理移除卡失效。

**右键也带版本参数**：detail 页 `CardDetail.render` 不接收 URL 版本参数（`?dbf=` 唯一参数），
带上也无效；右键开的是"当前最新全量详情"，语义与 cards 一致即可。

## Consequences

表格行响应多一个 `bucket` 键（增量字段，向后兼容）；compare 页体积增加 detail 系列脚本/样式
（`detail/diff.js`、`detail/history.js`、`detail/component.js`）——cards 页已同款加载，无新增维护面。
约束: 抽屉 `from` 侧选版仅对 `removed` 桶成立；若未来 removed 桶语义改为"to 侧仍可见的规则移除单独分桶"，需重审该映射。
