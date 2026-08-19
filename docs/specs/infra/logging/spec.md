# infra/logging — 日志与错误追踪

所有管道统一的日志输出和错误管理。

## 目录结构

```
logs/
├── pipeline/<YYYY-MM-DD_HH-MM>/   # 过程日志：每次管线运行一个目录，每 step 一个 .log
│                                  #   （编排器 set_pipeline_run_dir 设定；轮转保留 5 个运行目录）
├── card_image/v<version>/<run>/   # card_image 崩溃/缺失取证（Player.log 副本）——
│                                  #   目录即地址，永不覆盖，不随过程日志轮转删除
└── infra/pg.log                   # PG 生命周期日志
```

- 路径一律经 `paths.root()` 解析（不依赖 cwd）。
- **过程日志轮转，证据不轮转**：`rotate_pipeline_logs(max_keep=5)` 只清 `logs/pipeline/`
  下的旧运行目录；取证与运行摘要（`artifacts/card_images/runs/`）是持久证据，不参与轮转。
- Web 服务日志由 uvicorn 自行管理，不在此 spec 范围内。

## 级别

| 级别 | 语义 | 退出码 | 通知 |
|------|------|--------|------|
| **fatal** | 管道无法继续——必要输入缺失、外部工具不可用、环境配置缺失 | ≠ 0，立即退出 | toast |
| **error** | 有问题但已降级处理——数据残缺、类型异常、解析失败 | ≠ 0，管道跑完后退出 | 无 |
| **warn** | 提醒——数据异常但无信息损失 | 0 | 无 |
| **info** | 正常运行的里程碑信息 | 0 | 无 |

- **error 累积**：管道不因 error 中止，但最终 exit code ≠ 0。日志末尾打印 summary（累计 error 数）
- **warn 不收集中断**：仅记录，退出码 0
- **fatal ≠ error**：fatal 是"不能做了"，error 是"做得不完美但可以继续"

## ErrorTracker

每个管道实例化一个 `ErrorTracker`，提供：

```python
tracker = ErrorTracker(logger)

tracker.error(msg)          # 记一条 error，计数 +1
tracker.fatal(log_msg,      # 记日志 + toast + sys.exit(exit_code)
              toast_title,
              toast_body=None,
              exit_code=1)
tracker.summary_and_exit()  # 打印 "N errors" 并 sys.exit(0 或 2)
```

`fatal()` 调用 `sys.exit()`——不抛异常，不返回。

## Toast 通知

Windows 原生 toast。fatal 时弹一次，展示失败原因摘要。skip（管道已完成）不弹通知。

实现：先尝试 `win10toast`，fallback 到 PowerShell toast。弹失败不阻塞管道（静默忽略）。

## 日志格式

```
2026-07-05 14:30:00 [INFO] Pipeline started
2026-07-05 14:30:05 [ERROR] Card 200: no set_id
2026-07-05 14:30:10 [FATAL] CARD.asset not found — exiting
```

格式：`YYYY-MM-DD HH:MM:SS [LEVEL] message`。UTF-8 编码。

每条管道运行以一行 `=` 分隔符开头，标注管道名和启动时间。
