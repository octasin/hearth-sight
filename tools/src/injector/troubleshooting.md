# 常见失败模式

排查 AlphaTool 渲染/注入问题时先扫此表。细节在对应 commit 里。

## 渲染失效

| 症状 | 根因 | 典型 commit |
|------|------|------------|
| export/ 零 PNG、日志 `changed=False` | `if (doExport && changed)` 门控过严——entry 设了 `noChange: False` 但无实际修改字段，`changed` 保持 false，渲染被跳过 | `3ec6433` |
| 有 `RenderAndSaveImpl entry`、无异常、无 PNG | `RenderAndSave` 用 `StartCoroutine` fire-and-forget 启动，`ImportJsonSelectAndRun` 循环结束后立即 `Application.Quit()` 杀掉未完成协程 | `3ec6433` |
| `CreateActor EXCEPTION: Object reference not set` | 游戏初始化未完成/资源尚未加载，第一次调用 CreateActor 时空引用。等 1s 重试通常可解 | `3ec6433` |
| 某张卡只有 entry 无后续日志 | Unity 引擎内部 crash（prefab 实例化/CAB 损坏/内存溢出），AlphaTool try-catch 触达不到。看 Player.log 中的 Unity 引擎错误 | — |

## 注入相关

| 症状 | 根因 | 典型 commit |
|------|------|------------|
| 启动无 `[inject]` 日志 | 漏了 `-offline` 命令行参数，Bootstrap 不加载 AlphaToolRuntime.dll | — |
| 游戏闪退 | 漏了 `-launch` 参数，游戏启动后直接退出 | — |
| 注入后游戏 crash、`Assembly.Load` 失败 | AlphaToolRuntime.dll 引用了 netstandard API（编译时未用游戏 mscorlib），运行时找不到类型 | — |

## 排查检查清单

1. 命令行参数：`-offline -launch -autoexport -export-delay N` 三个必填缺一不可
2. 日志：先看 `Player.log`（引擎级，最全）→ `Hearthstone.log`（游戏级）→ `AlphaTool.log`（简化摘要）
3. crash 后重启：`Player.log` 被覆盖，需同时看 `Player-prev.log`
4. PNG 零产出：检查 `[inject]` 日志中 `changed` 标志和协程完成情况
