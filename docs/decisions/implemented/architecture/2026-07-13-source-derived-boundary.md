# Decision: 源数据与衍生数据不共表

Status: implemented

## Problem

源数据（dbf 直接 ETL）与衍生数据（复杂计算产物）常呈 1:1 行对应， tempting
合并一表。判据三问：衍生过程可能失败？可能需要独立重跑？依赖同一行其他列
先写入？任一为是即应独立成表。

## Decision

**可失败的复杂衍生独立成表**（现行原则，2026-08-22 效力核对确认在世）：
card_text（渲染）、card_snapshot（打包 JSONB）、tag_stats / version_stats
（预计算）各自独立，源表（card_asset_data 等）保持 dbf 纯净列。重跑走
DELETE+INSERT 原子块，渲染中断不留半新半旧；源表永远是可重推下游的干净
基准。

**行内确定性翻译豁免**：card_tag 同行存 origin_value/is_power_keyword/
is_reference（dbf 原始）与 value/ref_value（C# GetTag 规则翻译）——经判据
三问检验合法（规则确定无可失败过程、随版本整表重写、单步 ETL 无跨步依赖），
origin 列保留兼作审计。这是豁免而非泄漏：与"可失败渲染混入源表"不同类。

## Alternatives considered

**card_text 并入源表（原案语境 card_raw）。** 四理由否决：合并后重渲染变
UPDATE 无原子回滚点；渲染错误会污染最后的干净副本；渲染需先读源列造成
写序死锁；分步提交留下"text 列 NULL 且永不回填"的崩溃恢复陷阱（此细节属
card_raw 时代历史语境——该表后被 card_asset_data + card_snapshot 组合取代，
原则不变、指称已改写）。

## Consequences

已知张力（2026-08-22 效力核对时发现）：翻译真值表在管线（物化列）与详情页
record 层（C# API 仿真）**双实现**，须人工同步——2026-08-23 收敛落地并升级：
record 切读列（反转本条 A 案的读形态；源定性=infra 函数仅写路径调用，读路径
零翻译逻辑），见 architecture/2026-08-23-tag-value-single-read-point.md。

来源: _import/claude-memory/project_source_derived_data_boundary.md
（2026-08-22 回填；效力核对=在世，card_tag 豁免经用户逐表核对确认）
