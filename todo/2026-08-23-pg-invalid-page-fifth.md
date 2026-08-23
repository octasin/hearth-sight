---
type: question
created: 2026-08-23
---
# PG 第 5 起 invalid page：磁盘边缘扇区 vs 内存驻留未定论

## 问题

card_asset_data_v201 block 3384 报 `invalid page`（checksums=on，真实校验和失配），
**重启即愈**（v201 全扫 24461 行通过、与 card_set 对齐）。与前四起不同：此次**无蓝屏
伴随**——磁盘边缘扇区（一次读坏、重读好）与内存/缓存驻留脏页两假设均开放。另待解：
今日错误未出现在 PG 服务器日志（日志中 invalid page 仅 2026-07-25 两起）。

## 卡点

定论证据未取：SMART 可靠性计数器需管理员权限（agent 侧 Access Denied）。

## 解锁条件

用户自跑（管理员 PowerShell）：
`Get-PhysicalDisk | Get-StorageReliabilityCounter`
看 Reallocated/PendingSectors 是否非零（非零 = 磁盘在重映射，支持磁盘假设）；
或下次复现时立即取证（错误时间 + 对应服务器日志段）。

## 关联

docs/decisions/implemented/architecture/2026-07-25-card-snapshot-archive.md（前四起
战例）；docs/_import/legacy-tests/LEDGER.md（本次记录）
