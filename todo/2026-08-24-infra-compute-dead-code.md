---
type: question
created: 2026-08-23
---
# compute.py（CompositeEngine）死代码嫌疑：删除裁决

## 问题

infra 批重写时发现 `src/infra/compute.py`（CompositeEngine + get_engine 惰性
单例，181 行）**全仓零消费者**——grep src/ scripts/ 仅自身定义，无任何模块
import；549 行测试（test_compute.py）是它唯一的"用户"。读同一
config/composites.toml 的 server/infra/composite_registry.py 是另一个活模块
（search 字段注册），与 engine 无关。

## 卡点

用户未拍板。若判死代码：删 compute.py + test_compute.py 共 730 行；若判保留
（如种族池复合字段重审 todo/2026-08-22-race-pool-fields-redesign.md 可能复用）：
test_compute.py 换入暂停至复用落地，存量 legacy 测试继续跑。

## 解锁条件

用户裁决。agent 建议：删除——零调用实证（与 search.py 死代码 trio 同型判例
2026-08-23，四案裁决准绳"补上/保留是否改变使用者决策"）；race-pool 重审
若需要引擎，git 历史可考古复原。

## 关联

src/infra/compute.py:14-181；tests/infra/test_compute.py；
战役蒸馏报告 decision 2026-08-24-tests-rewrite-report（病理 8'测死代码'）；
todo/2026-08-22-race-pool-fields-redesign.md（潜在复用方）
