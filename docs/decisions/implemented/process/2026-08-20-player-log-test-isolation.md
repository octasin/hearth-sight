# Decision: 测试隔离真实 Player.log + 取证目录惰性创建（W3 ⑦）

Status: implemented

## Problem

`_preserve_player_log` 在渲染缺失/崩溃时把 `%USERPROFILE%` 下真实 Player.log 拷入
`logs/card_image/v<version>/<run>/` 取证目录；测试未隔离该常量——本机装过炉石（真实日志存在）时
跑测试即污染取证树。存量 `logs/card_image/v_unknown/` 20M（7+ 个 run 目录）即实测残渣：
`v_unknown` 只可能来自 version_name 缺省的调用，而真实管线与 regen 均传 PG 版本名
（regen.py:47,106 `_get_current_version`），故纯测试产物（另经用户确认）。原实现还有一处
顺手病灶：无条件 `mkdir`——无源日志可拷时也留下空 run 目录。

## Decision

三层：① `tests/conftest.py` 全局 autouse fixture 将 `PLAYER_LOG`/`PLAYER_PREV_LOG` 钉到
tmp 下不存在路径（`exists()` 恒 False，取证树零写入）；② `_preserve_player_log` 改惰性建目录
——仅当确有源日志要拷时 `mkdir`（生产侧同样不再落空取证目录，spec 同步一句）；③ 删除存量
`v_unknown/` 残渣（删除证据链：目录名语义 + regen 传版本名的代码核实 + 时间戳成簇于测试会话 +
用户确认）。

## Alternatives considered

**patch `paths.root()` 重定向取证根。** 面更大，且只为已被①解决的问题。

**逐测试文件 patch。** 未来新增测试文件会重新引入污染；全局 autouse 一劳永逸。

**只删残渣不隔离。** 下次跑测试再污染，回到原点。

## Consequences

card_image 59 passed、全量 1206 passed 维持；删残渣并重跑后 `logs/card_image/` 确认为空
（零再污染）。约束: fixture 直写 render 模块常量，常量改名/迁移需同步本 fixture。
不适用范围: 真实取证行为不变——有 Player.log 时照常拷贝，地址语义（目录即地址、永不覆盖）未动。
