# pipeline — 管道编排器

按依赖顺序自动执行所有 asset 管道。入口：`src/pipeline.py`（通过 `run/pipeline.cmd` 或 `uv run python -m src.run.pipeline` 启动）。

> 详细的步骤注册表、跳过条件、依赖图见 `infra/pipeline.md`。本文件描述编排器的设计目标和执行框架。

## 设计目标

- **单一入口**：一条命令跑完整个数据更新流程
- **依赖感知**：自动按拓扑序执行，不手动排顺序
- **故障隔离**：单个 step fatal 时停止后续，但不回滚已完成 step
- **渐进实现**：未实现的 step 自动跳过，不阻塞已实现的部分

---

## STEP 声明

`STEPS` 列表是管道的**唯一清单**。每个元素是一个四元组：

```python
(name, display_name, [dependencies], module_path | None)
```

| 字段 | 说明 |
|------|------|
| `name` | 内部标识，用于依赖引用和排序 |
| `display_name` | 日志中显示的名称 |
| `dependencies` | 依赖的 step name 列表，必须在此 step 之前完成 |
| `module_path` | Python 模块路径，`None` 表示尚未实现 |

依赖关系形成 DAG（有向无环图），拓扑排序后执行。

---

## 执行流程

### 1. 拓扑排序

Kahn 算法：计算入度 → 零入度节点入队 → 依次出队并减少后继入度。排序失败（有环）→ 抛 `RuntimeError`。

依赖仅定义**顺序约束**，不传递错误状态——前驱 fatal 时后续不会执行（见第 3 节），但前驱 clean 完成则后续正常运行。

### 2. 逐 step 执行

每个 step 通过 `importlib.import_module(module_path)` 动态加载，调用 `module.main()`。

所有 step 在**同一进程**内运行——共享 PG 连接池、dbf 缓存、日志配置。每个 step 的 `main()` 自行管理连接生命周期（打开 → 使用 → 关闭）。

### 3. 退出码语义

每个 step 的 `main()` 通过 `sys.exit(code)` 终止。编排器捕获 `SystemExit`：

| Exit code | 语义 | 编排器行为 |
|-----------|------|------------|
| 0 | 干净完成（含 skip——幂等检测到已有数据） | 记录 `completed`，继续下一个 step |
| 2 | 完成但有 error（孤儿数据等，已降级处理） | 记录 `completed_with_errors`，继续下一个 step |
| 其他 | fatal——step 无法继续 | 记录 `fatal`，**停止整个管道** |

任意 step 抛未捕获异常 → 记录 `exception`，停止管道。

### 4. 汇总报告

管道结束后（正常跑完或因 fatal 停止），打印汇总表：

```
Pipeline summary:
  full_cs     OK
  version     OK
  card_raw    OK
  card_tag    OK (errors)
  card_foo    SKIP (not implemented)
  ...
```

---

## 日志

日志写入 `store/logs/assets/pipeline.log`（`setup_logger("pipeline")` 自动定位）。

每个 step 有自己的独立日志文件（`store/logs/assets/<name>.log`），编排器日志仅记录 step 级别的事件：启动、跳过、完成、fatal。

---

## 幂等性

编排器本身**不做幂等检查**——每个 step 的 `main()` 自行处理重复运行（查 `SELECT COUNT(*) FROM <table> WHERE version_id = %s`，有数据则 skip + exit 0）。

管道整体重跑时，已完成 step 瞬间跳过，只执行未完成的 step。

---

## 边界情况

- **全部已实现**：无 `module_path=None` 的 step，跑完整条链
- **全部未实现**：所有 step 跳过，退出码 0
- **fatal 后**：后续 step 不执行，汇总表标记 FATAL 位置
- **某 step 需重跑**：先手动清理该 step 的数据（`DELETE FROM <table> WHERE version_id = <N>`），再重跑管道——已完成的前驱 step 会瞬间跳过
