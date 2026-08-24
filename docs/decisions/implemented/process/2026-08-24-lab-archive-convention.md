# Decision: lab 归档格式维持 zip + 归档动作脚本化 + 魔数门禁

Status: implemented

## Problem

2026-08-24 归档时手敲 `tar -a -c -f x.zip`（Git Bash 无 zip 命令、GNU tar
发不出 zip）产出误命名 tar 的坏包，事后解出重打包修复。用户裁决：zip/tar
无明显优劣、用哪个无所谓，按事故根因在"留 py 脚本 / 切 tar"中定方案，
归档工具留脚本、文档写明归档必须走脚本。

## Decision

- **格式维持 zip**（存量三枚一致；Windows 原生可翻看；`python -m zipfile -c`
  实测递归/deflate 均可用，产生侧无障碍）；
- **归档动作脚本化**：`scripts/archive_lab.py <实验目录>` 固化"打包 →
  testzip → PK 魔数/条目数自检 → 删源目录"顺序——不可逆的删源被校验机械
  前置。这是脚本相对"切 tar"的实质优势：事故中花时间的不是打 zip，是校验
  与补救；tar 只省打字，删源仍靠自觉。治理动作可执行化规则第三次触发；
- **lab/AGENTS.md 写明归档一律用该脚本**（目录结构注释 + 生命周期 archive
  项两处指向）；
- **verify_repo 魔数门禁**：`lab/archived/` 只允许 .zip/.tar.gz 且扩展名↔
  魔数一致（PK / 1f8b），误命名包当场拦截。

## Alternatives considered

**切 tar.gz 顺反射。** 否决：消费侧丢 Explorer 原生浏览；删源目录的安全
前置不存在；脚本化后"命令顺手"优势消失。

**裸命令（python -m zipfile -c）写进 lab/AGENTS.md。** 实测可用，但删源
目录不被校验前置——半自动，事故形态仍可能重现（打完包手动 rm）。

## Consequences

手敲归档从"记得对"变"做不到错"；未来若切 tar.gz，脚本改输出格式一行 +
门禁已兼容 .tar.gz，存量 zip 不需迁移。

约束: archive_lab.py 不校验 NOTES 骨架——那是 verify_repo 对活跃目录的
职责，避免双源真相。
