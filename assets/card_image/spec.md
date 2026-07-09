# card_image — 卡图导出管道

游戏版本更新后，检测版本变化、确定导出范围、生成 `change_card.json`，启动游戏渲染卡图 PNG。

Python 管道负责：版本检测、范围判断、条目生成、分 batch、游戏启动/监控、崩溃恢复、黑名单管理。
C# AlphaTool 负责：注入后的游戏内渲染循环——读取 `change_card.json` → 逐张调用 CardRenderer → 写 PNG 到 `export/` → 写 checkpoint 文件 → `Application.Quit()`。

> C# DLL 注入、AlphaTool 渲染循环、checkpoint 机制的细节见 `tools/injection.md`。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| PG `card_raw` | 最新 + 上一版本 | `dbf_id`、`guid`、`set_id` |
| PG `card_tag` | 最新 + 上一版本 | tag 对比，不碰 card_raw JSONB |
| PG `card_text` | 最新 + 上一版本 | `export_text` 对比 |
| `state.toml` | `artifacts/card_images/state.toml` | 上次导出状态 |
| `render_blacklist.toml` | `artifacts/card_images/render_blacklist.toml` | 已知崩溃卡（跨版本持久化，新版本自动清理 stale entries） |
| 游戏安装目录 | `infra/paths/` | `paths.game()` → 游戏根目录 |

## 输出

```
artifacts/card_images/
├── current/                   # 最新版本全量 PNG
├── previous/                  # 上一版本（仅变更卡）
├── state.toml                 # 导出状态
├── render_blacklist.toml      # 已知崩溃卡
└── checkpoint.toml            # 断点续导（管道运行时存在，全部完成后删除）
```

Python 层产出：

| 输出项 | 说明 |
|--------|------|
| `change_card.json` | 游戏根目录，待导出卡牌列表 |
| `state.toml` | `current_version`、`current_version_name`、`exported_at`、`png_count` |
| `render_blacklist.toml` | 二分验证后写入确认/存疑崩溃卡 |

---

## 处理流程

### 1. 获取版本信息

从 `version` 表取最新 `version_id` 和 `version_name`。调用 `paths.game()` 获取游戏安装目录，`is_error` → fatal。

无 version 行 → fatal。

### 2. 确定导出范围

查询 PG 中上一不同游戏版本（`version_name` 不同且 `id < current` 的最大 id）。

**全量导出**（full）触发条件：
- `state.toml` 不存在
- `card_images/current/` 无 PNG 文件
- PG 无上一不同游戏版本

全量导出时清空 `current/` 和 `previous/`。

**增量导出**（incremental）：
- **始终**清空 `previous/`（diff 视图，不累积历史）
- 变更卡的 PNG 从 `current/` → `previous/`（同卡旧版留作对比）
- 0 entries 时也清空 previous/ 并写入 state.toml（标记此版本已处理）
- 仅导出有变化的卡 + 缺失/损坏 PNG 的卡

变化判断（四个维度，全走独立表，不碰 card_raw JSONB）：
- 新卡：`dbf_id` 在上一版本 card_raw 中不存在
- `card_raw.guid` 变化（IS DISTINCT FROM）
- `card_tag` 变化：同 `(dbf_id, tag_id)` 的 `tag_value IS DISTINCT FROM`，或 tag 数量变化
- `card_text.export_text` 变化（任意 locale 的 IS DISTINCT FROM）

缺失 PNG 检测：`{dbf_id}.png` 不存在或 0 字节 → 纳入导出。

### 3. 生成渲染任务

从 `card_raw` 加载卡牌（dbf_id、guid、set_id），从 `card_tag` 加载全部 tag。跳过无 guid 的卡。

**类型过滤**：跳过以下 card type（tag 202 值）——ENCHANTMENT(6)、GAME_MODE_BUTTON(12)、MOVE_MINION_HOVER_TARGET(22)、PET(45)。跳过 crash blacklist 中 status=confirmed 的卡。

渲染参数：

| 条目 | 规则 |
|------|------|
| `cardID` | `card_raw.guid` |
| `premium` | `NORMAL`；若 `tag 12=1` 且 `(tag 1440>1 或 set_id=1453)` → `GOLDEN` |
| `width` / `height` | 固定 512 / 707 |
| `useHeroStyle` | 见下方 BG 规则 |
| `useBattlegroundsStyle` | 见下方 BG 规则 |
| `outName` | `"{dbf_id}"`；HERO 变体 → `"{dbf_id}_hero"`；战棋变体 → `"{dbf_id}_bgs"` |
| `folder` | `"export"` |
| `waitTime` | 0.1；**最后一条 5**（确保最后一张卡渲染完成后再 quit） |
| `tags` | 该卡的全部 tag：`{tagId: tagValue, ...}` |
| `dynamic` | `false` |
| `noChange` | `false` |
| `export` | `true` |

#### BG 渲染规则（优先级从高到低）

| 优先级 | 条件 | 条目数 | 参数 |
|--------|------|--------|------|
| 1 | HERO（tag 202=3） | 2 | 第 1 条 `useHeroStyle: false`；第 2 条 `_hero` 变体，`useHeroStyle: true`。不受 BG 规则影响，不产生 `_bgs` |
| 2 | set_id = 1453 | 1 | `useBattlegroundsStyle: true`（BG 原生） |
| 3 | set_id ≠ 1453 且 tag 1440 > 0 | 2 | 第 1 条 `useBGStyle: false`；第 2 条 `_bgs` 变体，`useBGStyle: true` |
| 4 | 其他 | 1 | `useBattlegroundsStyle: false`，`useHeroStyle: false` |

### 4. 分 batch

条目按 `dbf_id` 分组（同卡变体不拆分到不同 batch），每组 ≤ 1000。若总数 ≤ 1000 则为单 batch。

### 5. 渲染循环（Phase 1）

**断点续导**：启动时加载 `checkpoint.toml`（若存在且版本匹配），跳过已完成的批次。每个批次完全成功后（collected == len(entries) 且无 suspect）原子写入 checkpoint（`os.replace(tmp, ck)`）。全部完成后删除 checkpoint 文件。蓝屏/断电最差丢一个批次。

对每个 batch：
1. 若在 checkpoint 中 → SKIP
2. 清理游戏目录 `export/`（清空上批残留的 checkpoint 和 PNG）
3. 同步 `render_blacklist.txt` 到游戏根目录（AlphaTool 侧防御）
4. 写入 `change_card.json` 到游戏根目录（最后一条 `waitTime=5`）
5. 启动游戏：`Hearthstone.exe -offline -launch -autoexport -export-delay 10`，超时 600s。不重定向 stdout/stderr（继承父进程，Unity + AlphaTool 控制台输出同时可见）
6. 收集 PNG：`export/*.png` → `artifacts/card_images/current/`
7. 崩溃检测：检查 `export/checkpoints/` 残留文件
   - 有残留 → 按 outName 映射回 entry，标记为 suspect
   - 无残留但 crash → 整批标记为 suspect
   - 无 crash → 检查 missing PNG，逐条 log error
8. 缺失 PNG 或 crash 时，保存 Player.log 到 `logs/assets/player_batch_{N}_{tag}.log`（tag 为 `crash` 或 `missing{count}`）用于事后诊断
9. 清理 `change_card.json` 和 `render_blacklist.txt`
10. 批次间等待 10s

### 6. 二分验证（Phase 2）

有 suspect 时进入二分查找：

1. 按 cardID 去重 suspect
2. 构建 minimal test entry（`noChange=true`, `premium=GOLDEN`，不修改游戏数据）
3. 启动游戏 → 检测 crash → 收集 checkpoint 残留
4. 通过（no crash）→ 误报，清除
5. 单张 crash → 确认元凶，写入 blacklist status=confirmed
6. 多张 crash → 二分拆分，各自独立测试
7. 超时/无 checkpoint → 重试一次，仍失败 → 标记 status=suspected
8. 熔断：连续 3 次 no_checkpoint → 放弃
9. 上限：最多 10 次游戏重启

确认和存疑的黑名单条目写入 `render_blacklist.toml`。

### 7. 写入状态

```toml
current_version = 2
current_version_name = "36.0.0.245258"
exported_at = "2026-07-07T12:00:00+00:00"
png_count = 958
```

## 注入检测

Pipeline 在渲染前检查游戏 DLL 是否已包含 AlphaTool：

```python
data = open(dll_path, 'rb').read()
is_injected = b'A\x00l\x00p\x00h\x00a\x00T\x00o\x00o\x00l\x00' in data
```

未注入 → 部署 `AlphaToolRuntime.dll` 到游戏根目录 + 调用 `injector.exe <游戏DLL>` 注入 Bootstrap。注入失败 → fatal。

## 日志

日志写入 `logs/assets/card_image.log`。fatal 级别弹出 toast 通知。

## 与其他资产的关系

| 上游资产 | 使用方式 |
|----------|---------|
| `assets/version/` | 版本检测 |
| `assets/card_raw/` | dbf_id、guid、set_id |
| `assets/card_tag/` | tag 加载 + 增量对比 |
| `assets/card_text/` | export_text 增量对比 |
| `infra/paths/` | 游戏安装目录 |
