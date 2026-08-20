# Decision: card_image 磁盘阈值从静态 10G 改为按渲染规模动态计算（W3 ③）

Status: implemented

## Problem

`MIN_FREE_DISK_GB = 10` 是按"三份副本 12G"时代估的静态值；引入 v<version> 归档后，
全量导出瞬时新增占用 ≈ staging + previous 副本 + 归档 ≈ 3 × 全套（实测 2026-08-20：
current/ 32110 个 webp 共 6.45 GiB，3× ≈ 19.4 GiB）——静态 10G 既高估小批量增量运行
（浪费可用空间），又低估全量运行（≈20G 需求下 10G 门禁形同虚设）。

## Decision

阈值按本批规模动态计算：`need = 1.1 × (2 × n_entries × avg + full_bytes)`——staging 与
previous 副本各一份 entries、v<version> 归档一份全套；全套字节数**实测自 current/**
（全套镜像，avg = 总量/文件数），current 为空时以 entries × 兜底均值 256 KiB 估
（即首次全量：entries 即全套）。阈值 = max(10 GB 下限, need)；`CARD_IMAGE_MIN_FREE_GB`
环境变量保持**绝对覆盖**（运维拍板优先于计算），空值视同未设（原实现对空串会
`float("")` 崩溃，顺手修正）。测试四条：下限回退 / 不足 fatal / 动态实测
（构造 1 MiB avg × 20000 entries ≈ 42.9 GB，20 GB 拒 50 GB 过）/ env 覆盖压过计算值。

## Alternatives considered

**按 dbf 数 × 固定均值。** 迁移计划原文的提法；但 dbf 数不含变体（_bgs/_hero），
entries 数才是真实输出文件数，且均值可从 current/ 实测，无需拍固定常数。

**只调大静态值到 20G。** 换一个错误的常数：增量运行被无谓卡死，下个版本全套涨到 8 GiB
时又错。

**扫描 staging+归档实算占用。** 检查点在渲染开始前，staging 尚空、归档尚不存在——
只能估，实算无处可算。

## Consequences

增量运行阈值回落到 10 GB 下限（不再虚高），全量运行按真实规模放行/拦截
（当前数据 ≈ 21.3 GB）。约束: 兜底均值 256 KiB 只在 current/ 为空的首次全量生效，
此后以实测为准；卡图格式大改（如换编码）后 avg 自动跟随实测，无需改代码。
