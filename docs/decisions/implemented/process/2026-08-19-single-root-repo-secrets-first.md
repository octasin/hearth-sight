# Decision: 单一根仓库，密钥治理先于任何内容提交

Status: implemented

## Problem

旧仓库根无 git、5 个嵌套独立仓库（src/tests/specs/tools-src/renderer）——spec 与代码的
same-commit 纪律物理不可能（改代码的提交碰不到 specs 仓库）。config/（数千条人工标注）无任何
版本控制，.old.toml 手工备份是症状。run/check_pg.cmd 有 PG 超管密码明文、pg_config.toml 有
应用密码明文——一旦进入 git 历史不可逆清除；仓库被 bypassPermissions 的 agent 全权读写。

## Decision

单一根仓库；src/tests/specs/tools-src 四仓库历史 subtree 吸收（renderer/.git 属 ccb 快照机制，
不吸收）。密钥治理先于任何 git add：pg_hba 对本地连接配 trust 并删超管密码依赖、pg_config
密码置空后进 git、api_key 永久 gitignore；提交前 grep 复核密钥形态。

## Alternatives considered

**保留嵌套仓库。** same-commit 物理不可能，漂移内生；5 个 .git 的管理成本无收益。

**环境变量存密钥。** 钥匙仍插在锁上——全权限 agent 可读环境与文件；trust 从根上让密钥不存在，
且现状（明文躺文件）本就等价于本地全信任，trust 不降低安全水位。

**密钥文件 gitignore 其余照旧。** 可行但 pg_config 永为特例；trust 方案让它变成普通配置。

## Consequences

config 获得完整历史，.old.toml 保留为运行时一代兜底、git 承担跨版本历史；信任模型显式化：
仅本地连接免密。subtree 吸收后逐仓库 `git log -- <prefix>` 抽查（W5）。
