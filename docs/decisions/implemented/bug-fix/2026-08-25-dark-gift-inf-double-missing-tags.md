# Decision: 黑暗之赐 ∞ 列漏亮——4853/4854 双缺卡被 has_inf 条件挡住

Status: implemented

## Problem

cards 页黑暗之赐表格中，#132279 鹰身人之爪（`<b>圣盾</b>。<b>风怒</b>`）应点亮 ∞ 列
（无回合限制、永远可刷），实际不亮。用户从游戏行为定性"应该无限点亮"。

## Root cause

`bg_dark_gift.build` 的判定 `has_inf = max_turn is None and min_turn is not None`
（src/server/table_views/bg_dark_gift.py）。#132279 是全池唯一一张 **4853（起始回合）与
4854（截止回合）双缺** 的卡（L2：v322 池内 15 张缺 4854 的卡中 14 张带 4853，唯它双缺）——
`min_turn is not None` 把它挡在 ∞ 外；而双缺的语义恰是"无任何回合限制"。

## Fix

`has_inf = max_turn is None`（去掉 min_turn 条件）。影响面封闭：4854 有值的卡 max_turn
非 None 不亮；缺 4854 且有 4853 的 14 张原本就亮；唯一行为变化 = #132279 点亮。
真库验证：cards 表格（/api/cards/search）与 compare 表格（/api/cards/compare）该卡 inf
均输出 ∞。

## Alternatives considered

**给 #132279 补管线侧 tag 数据**：数据缺失是游戏侧事实（双缺 = 无限制的忠实表达），
不是管线漏抽——改判据而不是改数据。

## Consequences

无（判定条件放宽到恰含唯一漏网卡）。
