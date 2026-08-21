# Decision: card-text-oracle 升格常驻工具——C# 静态参照计算 + 裁决注册表

Status: implemented

## Problem

对齐审计（todo/2026-08-20-cardtext-alignment-audit）靠人读 5,379 行反编译 C# 对照 port，
不可持续；type 47（UNIVERSAL DSL）因 2000 行解析器不移植被封闭。lab 实验
（2026-08-21）验证了"反编译源码原样编译 + 环境接缝 stub + dotnet"模式可产出全部
48 builder 的静态语义输出（499,982 结果 0 异常，~4s）。

## Decision

**oracle = 「C# 静态路径的参照计算」，不是「显示真值」**（用户裁决 2026-08-21）：port 的
刻意偏离（31 泛称/9·18·24·32 Entity 模拟/占位符「」/语言规则取首项/41·43 简化）是结合
实际卡片得到的显示语义知识，是资产不是欠账。oracle 机械化审计**证据**，裁决仍属人。

落地形态：

1. `tools/card_text_oracle/`：csproj + Program（harness）+ Stubs（环境接缝）+ src/
   （builders = card_text_cs 拷贝 / real = full_cs 支撑源拷贝），挂 `tools/build.py`
   （每版随 card_text_cs 刷新重编），产物 `tools/bin/card_text_oracle/`
2. `scripts/export_oracle_input.py`：PG 最新版卡表+tags+keyword_text →
   `artifacts/card_text_oracle/oracle_input.json`（含坏行 textsend 兜底）
3. `scripts/compare_oracle.py`：oracle vs port，三分类——一致 / **已裁决差异（注册表）** /
   待裁决。注册表 = compare 内 ADJUDICATED 规则集（每条带理由+裁决日期），v322 全量
   战果：一致 428k+ / 已裁决 71k / 待裁决 84（0.017%）
4. **用户保证（promote 前提）**：刻意设计永远活在注册表白名单里，diff 门禁的不变式是
   "port 与 oracle 的一致性**超出注册表的部分**为零"，不是"完全一致"——任何人不得以
   "向 oracle 看齐"为由抹掉「」等刻意设计；port 仍是唯一生产渲染器，oracle 不进管线

EntityDef cardId 用 noteMiniGuid（真 cardId；dll 按 GUID 索引、dbf.unity3d 按 dbf_id、
其余 unity3d 按 GUID——用户口述 2026-08-21）；type 13 等按 cardId 模式分发的 builder
依赖它（dbfId 键会失真，实验期判例）。

## Alternatives considered

**切换生产渲染器为 C#。** 被"参照计算非真值"定性否决——server-mediated 族（31 种族槽）
与 Entity-only 族（9 等）的 C# 静态输出本就不等于显示真值，切换反而丢失 port 的显示
语义积累；且 stub 层会成为新的小端口面。触发器留档：连续 2+ 版本 pending manifest、
结构性 mismatch 族、47 依赖卡 ≥2 时重议。

**审计仍靠人读代码。** 48 builder × 平均百行的对照不可持续，且这次实测人读 4 结论错 3
（证据分级判例）——机械化证据层是唯一可持续形态。

**注册表外置 config（TOML）。** 匹配器需要代码表达力；规则数 ~10 且带裁决语境，
脚本内 docstring 注册表 + decision 存档已够，外置反而制造双事实源。

## Consequences

审计从"读源码"变"读 diff 报告"；type 47 解封（oracle 全展开，port 回退行为已入注册表）；
审计卡工作清单 = 待裁决 84 条（15/19/20/23/28/30 零散族 + `${0}`/`$@`/`#{N}` 标记-花括线
族 + deDE `|N` 规则）。stub 语义选择表见 specs/tools/card_text_oracle/spec.md（新的
小端口面，每版随 full_cs 刷新需对照）。enUS 复数 171 条 reopen 条件：GetPluralIndex
参考实现已在仓（GameStrings.cs:2408，~百行可移植，oracle 可验证）。
工具链判例：ilspycmd 反编译外部程序集（UberText.dll）定位"神秘清理"的完整路径见
notes/ubertext-layout-markers.md。
**同步门禁（2026-08-22 补）**：src 拷贝靠手工同步是本工具唯一无报警的缝（忘同步 =
旧源假安心）——已机制化为 compare 入口 check_source_sync（全集哈希/子集索引/完整性
清单/版本对账，失配拒出报告，测试 7 例），判例：门禁首跑即抓 real 子目录布局误报
与"删文件不可测"两处自身缺陷。
