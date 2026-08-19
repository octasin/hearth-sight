---
type: task
created: 2026-08-19
---
# P2 迁移（字节级保真）

## 目标

src/tests/specs/tools-src 四仓库历史 subtree 吸收入根仓库；轻量内容复制；重量目录移动。

## 判据

`git log --oneline -- src` 可追到旧仓库历史；新根 `uv sync` 通过；
硬编码 `D:\code\hearthstone` 的 3 处生产文件改毕；artifacts/backups 移动前后 du 对账一致。

## 关联

docs/_import/migration-plan-v1.md W5 / §1.6
