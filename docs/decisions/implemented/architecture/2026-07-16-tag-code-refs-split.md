# Decision: tag_code_refs 独立管线——正交、零耦合、artifact 格式约定

Status: implemented

## Problem

tag 代码引用生成（tag 在 C# 反编译代码中的引用扫描）原是 tag_registry
管线的子步骤：文本扫描逻辑与标注状态机耦在一个 step 里，且枚举名→
tag ID 转换依赖读 `tag_registry.toml` 的 `game_tag_name`。

## Decision

**独立管线 step，与 tag_registry 正交**（2026-07-16）：处理逻辑
（文本扫描+提取）和 tag_registry 的 state machine（标注/校验/退役
判定）是两件事；两者零数据依赖，spec、管线代码、格式定义互不进对方
目录。

**enum_extractor 反查取代 tag_registry 镜像。** 原输入依赖
`tag_registry.toml`（取 game_tag_name 做 ID 转换）——用户指出多余：
`enum_extractor.extract("GAME_TAG")` 反转即得 `{enum_name: tag_id}`。
tag_registry 是标注记录，不是 GAME_TAG 枚举的镜像；CARD_TAG-only 的
tag 本就没有 game_tag_name、也不会出现在 C# 代码引用中。触发时机
只需 full_cs 完成，不等 tag_registry。

**产物与格式定义的家**：TOML 产出在 `artifacts/tag_code_refs.toml`
（管线全量重建的只读产物，API 直读）；格式定义新建
`specs/schema/artifact/` 子目录——与 `schema/config/`（人手可编辑
TOML 的格式定义）平级，语义为"管线产出 TOML 的格式定义"，后续
artifacts 产物同此归位。

**上下文提取 = 纯大括号正向扫描。** Pass 1 建字符偏移表（处理
`$"..."` 插值字符串的 code hole depth），Pass 2 用干净括号列表正向建
scope 树（push/pop，不识别签名内容、不区分 namespace/class/method）
——替代启发式签名识别（18 个代表 case 验证）。算法详情见
specs/pipeline/tag_code_refs/spec.md（现状记述比原始 memory 更全）。

## Alternatives considered

**留在 tag_registry 子步骤。** 正交逻辑共生死，状态机改动波及扫描。

**读 tag_registry.toml 做枚举名转换。** 多余代理，且语义错位（见
Decision）。

**启发式签名识别。** 脆弱——签名形态无界，大括号配对是唯一可靠结构。

## Consequences

CARD_TAG-only tag 天然不会误入代码引用；管线 DAG 中 tag_code_refs
与 tag_registry 并行无序约束。snippet 截断上限后因括号不配对问题
删除（snippet 范围=scope 全体，2026-07-17 判例）。

来源: _import/claude-memory/project_tag_code_refs_split.md
（2026-08-22 回填，P4-②②；现状核对=在世：specs/pipeline/tag_code_refs/
+ specs/schema/artifact/tag_code_refs.md）
