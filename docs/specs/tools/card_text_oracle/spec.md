# tools/card_text_oracle — C# 静态语义参照计算 oracle

反编译 builder 源码原样编译 + 环境接缝 stub，输入 PG 导出卡数据，输出全部
CardTextBuilder 的 `BuildCardTextInHand(EntityDef)` 结果，供与 Python port diff。
定性：**参照计算，不是显示真值**（decisions/…/2026-08-21-card-text-oracle-promote.md）。

## 布局

目录：`tools/card_text_oracle/`（Oracle.csproj net10.0 + Program.cs harness +
Stubs.cs 环境接缝层——唯一的"新端口面"，语义选择见下表 + `tools/card_text_oracle/src/`
两子目录：builders/ = artifacts/card_text_cs 拷贝 48 builder+factory 原样、real/ =
artifacts/full_cs 支撑源拷贝 TextUtils/GameStrings/GameStringTable/DbfLocValue/枚举 原样）。

## 三步流程

```bash
uv run python scripts/export_oracle_input.py                    # PG → artifacts/card_text_oracle/oracle_input.json
tools/bin/card_text_oracle/oracle.exe <input.json> <output.json> [gameRoot]   # ~4s 全量
uv run python scripts/compare_oracle.py                          # 三分类 diff 报告
```

游戏版更新后：card_text 管线 refresh_cs 刷新 card_text_cs → 手工同步拷贝两目录 →
`uv run python tools/build.py` 重编。

## stub 语义选择表（每版随 full_cs 刷新对照）

| 接缝 | 选择 | 依据 |
|---|---|---|
| GameMgr.Get() | null | 静态卡无对局 → TextUtils 跳过 ∞ 替换 |
| HearthstoneApplication | IsPublic=true / IsInternal=false | 公开版客户端语义 |
| Localization | 可设 locale；SupportedLocales 序=导出序 | 按名字灌值，序差不错位 |
| GameDbf.KeywordText | PG keyword_text 灌入 | 真表 |
| EntityDef cardId | **noteMiniGuid**（无 guid 回退 dbfId 键） | dll 按 GUID 索引；type 13 等按 cardId 模式分发依赖它 |
| Entity/GameState 等单例 | null 单例 | 静态路径防御分支走"无游戏"侧 |
| UberText.RemoveMarkup… | passthrough | 仅 type 38 Entity 路径用 |
| Debug/Time | 全局唯一类 | 真源无 using UnityEngine 也能解析 |
| 坏行兜底 | export 侧 textsend 预扫 + U+FFFD | PG 内存损坏事件协议（notes/pg-pitfalls.md） |

## 已知边界

- 仅 EntityDef 路径（Entity 路径需 GameState，静态无意义）
- 字符级解析标记在产物里保留（[x][b][d]/_），compare 侧分类处理
- KeywordTextDbfRecord/CardDbfRecord 为最小 stub（真类带 Dbf 框架依赖过重）
