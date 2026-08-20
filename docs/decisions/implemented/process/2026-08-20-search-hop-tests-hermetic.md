# Decision: search hop 三条已知失败修复——fixture 钉名，parser 单测与活 registry 解耦

Status: implemented

## Problem

3 条 hop 测试（forward/backward/chained）自迁移基线起失败。根因经 PG 对账定性：测试期望名
"英雄技能牌"→tag 380、"升级技能牌"→tag 1086 **从未存在于任何一版** `config/tag_registry.toml`
（现行与 `.old` 备份中实名均为 指向英雄技能 / 指向升级后英雄技能；PG `tag_enum`
TAG_CARDTYPE=10 的 zhCN"英雄技能"佐证语义归属）——出生即红，非退化。暴露的结构问题：
parser 单测经 `find_tag` 读三写者活数据（registry 的 name 可被管线再生成 / Web 编辑 /
人工标注任意改写），活数据一改名测试即红。

## Decision

`tests/search/conftest.py` 新增 `hop_names` fixture：向 `tag_registry._index` 钉入
`{"英雄技能牌": 380, "升级技能牌": 1086}`，yield 后清除；三条测试挂 `usefixtures`。
活 registry 一字不动（不为测试改数据）。AGENTS.md 测试基线行同步更新为全绿
（顺带核实：card_text 测试文件收集错误亦已消亡，当前 1206 collected / 1206 passed / 0 error）。

## Alternatives considered

**改测试名追现名（指向英雄技能）。** 三写者再改名即再红——治症状留病灶，本失败即由
"测试名与活数据各自演化"产生。

**给活 registry 加测试期望的别名。** 数据迁就测试，方向反了；且别名是用户可见的搜索
跳转输入空间，为测试污染它不合适。

**全文件 hermetic fixture registry（字段名/枚举名一并钉死）。** 方向正确但超出本项范围：
字段名（费用/生命值等）读活 config 是存量耦合且当前绿，待其真出问题再做整体解耦。

## Consequences

search 144 passed；全量基线 3 failed + 1203 passed → **1206 passed 全绿**（回归判据从此只看新增）。
不适用范围: 字段名层面的活 config 耦合不在本项内（见第三备选）。
约束: fixture 直写 `_index` 私有 dict，TagRegistry 索引实现若变更（如改为按需重建）需同步本 fixture。
