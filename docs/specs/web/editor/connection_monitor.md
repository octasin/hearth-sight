# connection_monitor — 连接监控（不作）

> **决定（2026-08-02）：明确不作。** 服务绑定 127.0.0.1 本地使用，PG 断开时页面本身即报错，心跳指示灯无实际收益。

前端轮询心跳 + 服务端空闲自关。替换旧 4s 固定轮询方案。

## 整体架构

```
浏览器                                    FastAPI
──────                                    ───────
connection_monitor.js                     /api/heartbeat (GET)
  │                                         │
  │  ── 每 8s (稳定) / 5s (不稳定) ──→      │  更新 _last_heartbeat
  │                                         │
  │  visibilitychange → hidden             │
  │    暂停心跳                              │  _idle_watcher (asyncio task)
  │  visibilitychange → visible             │    每 15s 检查
  │    立即发一次快检                         │    _last_heartbeat > 120s → sys.exit(0)
  │                                         │
  │  连败 → 指数退避 (1s→30s)               │
```

## 服务端

### 端点

`GET /api/heartbeat` — 无 DB 查询，纯内存。返回 `{"status":"ok","server_time":"...","uptime_seconds":N}`。

频率限制：距上次心跳 < 2s → 429。防止 `forceHeartbeat` 或 visibility 恢复时的突发请求。

### 空闲自关

`heartbeat_lifespan` 中启动 `asyncio.create_task(_idle_watcher())`。每 15s 检查 `_last_heartbeat`，超过 `IDLE_TIMEOUT`（120s）→ `sys.exit(0)`。

`_last_heartbeat` 初始为服务启动时间——CMD 脚本会在 1-2s 内打开浏览器，首个心跳到达后重置计时器。

### 模块位置

`src/server/heartbeat.py` — 独立模块，通过 `heartbeat_lifespan` 和 `router` 两个导出集成到 `src/server/main.py`。

## 前端

### 模块

`src/web/connection_monitor.js` — IIFE 封装，暴露 `window.HearthstoneConnection`。

API：

| 方法 | 说明 |
|------|------|
| `start()` | 启动心跳轮询，页面加载时调用 |
| `stop()` | 停止心跳，设 disconnected 状态 |
| `onStateChange(fn)` | 注册状态变更回调：`fn(state, consecutiveFailures)` |
| `getStatus()` | 当前状态：`init` / `stable` / `unstable` / `reconnecting` / `disconnected` |

### 心跳策略

| 状态 | 进入条件 | 间隔 |
|------|---------|------|
| `stable` | 连续心跳成功 | 8s |
| `unstable` | 最近一次失败 | 5s |
| `reconnecting` | 连续 2 次失败 | 1s → 2s → 4s → 8s → 16s → 30s（指数退避，上限 30s） |
| `disconnected` | `stop()` 调用 | 停止，不再轮询 |

### 动态调整

- **用户空闲**：最后交互 > 30s → 间隔翻倍（最大 60s）。交互事件：`keydown` / `click` / `input` / `scroll` / `focus`
- **页面隐藏**：`visibilitychange` → hidden → 暂停心跳（`clearTimeout`）；visible → 立即发快检（300ms），状态为 `unstable`（如有历史失败）或 `stable`
- **超时**：每个请求 5s 超时（`AbortController`），超时视为失败

### 状态指示器

每个编辑器页面的 topbar 内，`topbar-spacer` 右侧：

```
<span class="cs-text" id="cs-indicator">
  <span class="cs-dot green"></span>已连接
</span>
```

| 状态 | 圆点色 | 文字 |
|------|-------|------|
| `stable` | `--color-status-new`（绿） | 已连接 |
| `unstable` | `--color-status-changed`（橙）+ pulse 动画 | 连接中... |
| `reconnecting` | `--color-status-changed`（橙）+ pulse 动画 | 重新连接 (N) |
| `disconnected` | `--color-status-error`（红） | 已断开 |

CSS 直接写在页面 `<style>` 中（非 tokens.css）——连接监控是横切关注点，每个页面独立持有样式更简单。

## 设计决策

| 决策 | 理由 |
|------|------|
| 轮询而非 SSE/WS | MVP 优先。50 行 JS + 56 行 Python，零新依赖，`curl` 可调试。预留 SSE 升级路径（重构成本 ~30 分钟） |
| 120s 空闲超时 | 辩论收束折中值。30s 太激进（覆盖不了 OS 休眠/长时间阅读），300s 太保守（WS/SSE 方案不需要这么长） |
| 2s 频率限制 | 防止 visibility 恢复 + 手动触发瞬间堆积请求 |
| visibility 暂停而非断连 | 最小侵入修正。旧方案"不做处理"会导致永远不自关；主动断连耦合过高 |
| 空闲时加倍间隔 | 30s 无交互 → 16s 心跳。降低请求量，加速自关倒计时，用户无感 |
