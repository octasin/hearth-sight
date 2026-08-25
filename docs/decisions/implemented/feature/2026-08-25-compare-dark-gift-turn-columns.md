# Decision: compare 接入 dark_gift 动态回合列——轴并集 + 三态 dot

Status: implemented

## Problem

`bg_dark_gift.build` 返回 `(rows, turn_columns)` 二元组（动态回合列 turn_3…turn_N/∞ 按
版本数据计算回合范围）。search 路径有 tuple 拆包分支并把动态列并入配置
（table_search.py），compare 路径没有——tuple 被当行列表迭代，`AttributeError`
直接 500（compare/api.py，v321→v322 TestClient 复现）。此外回合列在 compare 里需要
自己的 diff 语义：格子在 cards 页是绿色 turn-dot（"在圈=绿"），与 compare 惯用的
"新值=绿" stats 语义撞色。

## Decision

（配色与三态语义为 2026-08-25 用户裁决）

- **tuple 拆包 + 轴并集**：compare 表格分支与 table_search 同款拆包；动态回合列取
  from/to 两侧 extras 的**并集**（turn_N 数字序、∞ 殿后），列集本身随版本变化
  （轴缩短/伸长）直接可视。
- **三态 dot**（compare 专用 class，cards 页 turn-dot 不变）：每回合格 = 该回合
  "在圈与否"的版本 diff——**灰 = 退出圈（变短）、黄 = 保持、绿 = 新入圈（变长）**；
  两版都不在圈 = 暗点。绿沿用 cards 页 on 态的绿（oklch 0.62 0.18 145），"新入圈=绿"
  与"在圈=绿"同族延续。∞ 列同三态（上限摘除 → 绿∞，新增上限 → 灰∞）。
- **物理单侧零特例推广**：from-only 卡整圈灰、to-only 整圈绿——同一规则覆盖。
- **判定载体 = turn_range 元数据**：build 行附 `{"min", "max"}`（None = 无下/上限，
  机器可读），compare 据此算三态；search 路径不消费该键（列配置未声明即不显示）。

## Alternatives considered

**解析 build 输出的 turn-dot HTML 字符串判定在圈**：零 build 改动，但字符串匹配脆弱
（改样式即断），否决——元数据键十行以内，显式契约。

**回合列走 stats 语义（旧灰新绿）**：cells 常态就是绿色（在圈=绿），"新=绿"撞色；
且回合列是布尔指示不是数值，stats 的旧新并排不适用。

**两侧轴各建列不并集**：列集不同则表格错位；只在 from 轴的列承载"轴缩短"信息，
丢弃即丢版本故事。

## Consequences

黑暗之赐是 compare 第一个"列集随版本变"的视图，`_merge_turn_columns` 即该通用机制的
首个消费者；后续若新增动态列视图沿用同协议（tuple + extra_columns + 元数据键）。
约束: 三态色的"绿"与 cards 页"在圈=绿"语义相关但不同义（新入圈 vs 当前在圈），
compare 页内自洽；暗色主题下三态对比度未专项调优，实看后再迭代。
