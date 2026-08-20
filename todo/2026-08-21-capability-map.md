---
type: task
created: 2026-08-21
---
# capability-map：根 AGENTS.md 补能力地图节

## 目标

根 AGENTS.md 新增「能力地图」节（~20 行表：能力 | 一句话目的 | 入口），补齐"系统能做什么"
这一知识层——现有区域地图只答"东西在哪"，specs 只有机制口吻目的；服务端 28 路由 /
6 run 命令 / 9 管线 step 的产品能力无处一览（判例：修复队列、card-text-debug 等 feature
靠口口相传发现）。

## 判据

- 28 条路由全部归并覆盖（≈10 能力行）+ 管线产品结果 + run 命令；
- 每行目的为"给谁干什么"口吻（非机制口吻），入口可点击解析；
- 不新建文件/目录/校验；面积锁 ~20 行（防大全化，dsh 删索引判例）；
- 手写目的基于逐路由阅读（不是路由名猜义）。

## 关联

参照背书：docs/notes/reference-projects.md（dsh architecture.md / pika package-manifest）；
升级触发器已议定：大面积过期时转生成式 manifest（路由/命令机械枚举 + 目的手填）。
