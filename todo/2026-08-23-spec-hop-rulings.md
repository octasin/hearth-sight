---
type: question
created: 2026-08-23
---
# 战役裁决队列：spec hop #1/#3 + search.py 死代码

## 问题

普查挖出的分歧待用户拍板。#1/#3 为"spec 声明行为、代码零实现"同型（判例 #2
tag_code_refs 200 行上限已裁：删 spec 对齐代码）；#4 为死代码（server 批发现）：

1. **#1 card_snapshot**：spec 日志表 error 场景"行构建异常（record skipped）"——
   main.py 构建循环无 per-row 守卫，异常即整体 crash，无 skip 语义；
2. **#3 tag_registry**：spec 7d 引用完整性第三行"enum_ref 指向不存在的 metadata
   key → 'metadata key <key> 不存在'"——代码统一走"enum_ref 无法解析（tag_enum
   中无对应 variant）"，第三种 reason 无实现。
3. **#4 search.py 死代码 trio（server 批，2026-08-23）**：`_classify` /
   `_lookup_field` / `_process_groups`（src/server/api/search.py，~90 行）仅彼此
   引用，生产端点（search_parse/cards_search/compare）全走 `parser.parse()`；
   且 `_process_groups` 自带 KeyError bug（scope 递归读 `inner_result["rejected"]`，
   顶层无此键——真被调用会 500，从未炸出因全仓零调用）。旧测试 23 条曾为它们
   上防线（编排回避病理：只测纯函数，不测也无人测端点）。

## 卡点

用户未拍板（攒批裁决，不阻塞重写主线）。

## 解锁条件

用户裁决。agent 建议：#1/#3 均删 spec 对齐代码（与 #2 同型——错误消息二分已够
用）；#4 删除三个函数及 test_search_api 的死代码注释随之简化（全仓 grep 零调用
实证 + bug 从未触发的证据链在 LEDGER server 节；保留的唯一理由是"未来可能复用"，
不符合"删了再说，git 有历史"的仓风）。

## 关联

docs/specs/pipeline/card_snapshot/spec.md 日志表；docs/specs/pipeline/tag_registry/
spec.md 7d；src/server/api/search.py:122-254；docs/_import/legacy-tests/LEDGER.md
（server 节死代码登记）
