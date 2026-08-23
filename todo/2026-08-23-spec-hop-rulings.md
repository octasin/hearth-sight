---
type: question
created: 2026-08-23
---
# 战役裁决队列：spec hop #1/#3（spec 声明着无实现的行为）

## 问题

普查挖出的两条 spec↔code 分歧待用户拍板，均为"spec 声明行为、代码零实现"同型
（判例 #2 tag_code_refs 200 行上限已裁：删 spec 对齐代码；判例 #4 search.py 死代码
trio 已裁并落地：139 行删除，2026-08-23）：

1. **#1 card_snapshot**：spec 日志表 error 场景"行构建异常（record skipped）"——
   main.py 构建循环无 per-row 守卫，异常即整体 crash，无 skip 语义；
2. **#3 tag_registry**：spec 7d 引用完整性第三行"enum_ref 指向不存在的 metadata
   key → 'metadata key <key> 不存在'"——代码统一走"enum_ref 无法解析（tag_enum
   中无对应 variant）"，第三种 reason 无实现。

## 卡点

用户未拍板（攒批裁决，不阻塞重写主线）。

## 解锁条件

用户裁决（agent 建议：均删 spec 对齐代码，与 #2 同型——错误消息二分已够用，
不值得为第三种文案加分支）。

## 关联

docs/specs/pipeline/card_snapshot/spec.md 日志表；docs/specs/pipeline/tag_registry/
spec.md 7d；docs/_import/legacy-tests/LEDGER.md（hop 登记）
