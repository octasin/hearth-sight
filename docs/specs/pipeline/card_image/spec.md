# card_image — 卡图导出管道

游戏版本更新后，检测版本变化、确定导出范围、生成 `change_card.json`，启动游戏渲染卡图 WebP。

Python 管道负责：版本检测、范围判断、条目生成、分 batch、游戏启动/监控、崩溃日志、黑名单过滤、重生成队列集成。
C# AlphaTool 负责：注入后的游戏内渲染循环——读取 `change_card.json` → 逐张调用 CardRenderer → 写 WebP 到指定的临时目录（libwebp P/Invoke）→ 写 checkpoint 文件 → `Application.Quit()`。

> **渲染引擎**：`src/card_image/`（entries.py / render.py / regen.py），管道和手动重生成共享。引擎 spec 见 `specs/infra/card_image.md`。
>
> C# DLL 注入、AlphaTool 渲染循环、checkpoint 机制的细节见 `docs/specs/tools/alphatool/spec.md`。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| PG `card_asset_data` | 最新 + 上一版本 | `dbf_id`、`guid`、`name` |
| PG `card_set` | 最新 + 上一版本 | `set_id` |
| PG `card_tag` | 最新 + 上一版本 | tag 对比 |
| PG `card_text` | 最新 + 上一版本 | `export_text` 对比；**zhCN export 是图面文字的内容输入**（见渲染覆盖） |
| `state.toml` | `artifacts/card_images/state.toml` | 上次导出状态 |
| `render_blacklist.toml` | `artifacts/card_images/render_blacklist.toml` | 已知无法渲染的卡（手动维护，按 dbf_id） |
| `regeneration_queue.toml` | `artifacts/card_images/regeneration_queue.toml` | 手动坏卡重生成队列（管线增量时顺手修复） |
| 游戏安装目录 | `infra/paths/` | `paths.game()` → 游戏根目录 |

## 输出

```
artifacts/card_images/
├── current/                   # 最新版本全量 WebP（渲染完成后从 staging/ 移入）
├── previous/                  # 上一版本（仅变更卡 WebP）
├── staging/                   # 渲染临时目录（管道运行时存在，完成后清空）
├── runs/                      # 运行摘要档案：每次运行追加 <version>_<run>.toml
│                              #   （scope/collected/missing[]/crash_rendering/duration/evidence_dir）
├── state.toml                 # 导出状态（当前指针，原子写 tmp+replace）
├── render_blacklist.toml      # 已知崩溃卡
├── checkpoint.toml            # 断点续导（管道运行时存在，全部完成后删除）
└── regeneration_queue.toml    # 手动坏卡重生成队列
```

崩溃/缺失取证（Player.log 副本）写入 `logs/card_image/v<version_name>/<run_id>/`，
目录即地址、永不覆盖、不随管线日志轮转删除；目录仅在实际存入证据时创建（无源日志不落空目录）；
运行摘要的 `evidence_dir` 字段指向它。

`current/` 下每个卡图只产出 `.webp`（lossless WebP，由 C# 层 `libwebp` P/Invoke 编码），如 `1234.webp`。

**透明边距（渲染产物几何）**：画布固定 512×707，四周带透明边。测量法：PIL
`alpha.getbbox()` 双阈值——α≥1（含淡光环）与 α≥128（实心）；未标注处默认
α≥1。数值依据 2026-08-24 全景扫描（36.2.2 全量 32110 张，类型×变体 21 组，
取代早期典型卡抽样）。几何按渲染模板量子化（组内多为固定档位），族间差异显著：

- **标准卡框族**（普通帧 MINION/SPELL/WEAPON/HERO/HERO_POWER/LOCATION + `_bgs`
  + BG 任务奖励/法术/伙伴，24219 张）：边距逐侧中位 L 12.1 / T 11.2 / R 14.5 /
  B 13.3%，全距 3.3–17.8%（LOCATION 顶仅 ~5%）；可视区中位 382×534px
  （74.6% × 75.5%）。alpha 硬边为主——双阈值中位逐侧一致，透明边即框外
  留白；尾部少数卡带 ≤7pp 淡光环（如 R 侧 p5 7.8 vs 实心 11.3）。旧叙述
  "边距 ~7-14%"低估右边距（中位 14.5、p95 16.6）。角落为斜切式浅倒角
  （每侧 ~2–4.5%），占位框 7px 圆角（≈3.5% 卡宽）同量级。
- **例外族**：佣兵技能（4441 张，圆角框）L 仅 4.5%、可视宽 85%；BG 饰品
  带**目检不可见的淡光环**（α≥1 边距 4.3–8.9% → 实心 6.2–15.6%，偏移至
  10pp）；BG 异常"近满幅"系 α≥1 辉光假象，实心美术图内缩至边距 ~8–11%；
  无 tag202 特殊卡 9 张（DK 套牌插画等）15–18%。
- **hero 变体**（`_hero`，2939 张）透明远大于普通卡，且为两层：α≥1 光环
  外缘可视高 59.7%（酒馆英雄皮肤 55.7%；顶/底 20.2/20.1，酒馆 22.2/22.1
  ——旧叙述 ~52% 系笔误，与其判例 422/707=59.7% 不符）；实心人像（α≥128）
  再内缩 ~5pp：L/T/R/B 20.9/25.3/20.7/26.4%（酒馆 22.9/27.0/22.7/28.0），
  轮廓拱形（行宽自顶 45% 渐宽至底 100%）。网格 gap 管不到图内透明，hero
  视图用负 margin 收紧（`src/web/cards/style.css` `.card-grid-hero`
  `margin: -60px -30px`）。

工程应用：缺图占位框按 `top 11% / left 11% / right 14% / bottom 13%` 缩进
（`src/web/shared/card_grid.css` `.no-img-inner`）——与标准族全景中位差
≤1.1pp，适配；例外族（佣兵/异常/饰品）占位框偏缩进为已知偏差——占位框是
缺图回退，标准族占 84%，不为少数族分档（2026-08-24 全景复核，维持）。
目检判例（2026-08-24 视觉逐张复核 6 代表卡）：形状类型与可见光环目检可证，
但量级/对称性不可靠（武器卡内美术被误读为"圆形卡框"），淡光环目检直接
漏判（BG 饰品）——量级一律以像素阈值测量为准。

Python 层产出：

| 输出项 | 说明 |
|--------|------|
| `change_card.json` | 游戏根目录，待导出卡牌列表 |
| `state.toml` | `version_name`、`core_hash`、`exported_at`、`webp_count` |
| `render_blacklist.toml` | 已知崩溃卡（手动维护），管道仅读取过滤 |

---

## 处理流程

### 1. 获取版本信息

从 `version` 表取最新 `version_id` 和 `version_name`。调用 `paths.game()` 获取游戏安装目录，`is_error` → fatal。

无 version 行 → fatal。

### 2. 确定导出范围

查询 PG 中上一不同游戏版本（`version_name` 不同且 `id < current` 的最大 id）。

**全量导出**（full）触发条件：
- `state.toml` 不存在
- `card_images/current/` 无 WebP 文件
- PG 无上一不同游戏版本

全量导出和增量导出共用同一套目录管理逻辑——渲染期间写入 `staging/`，不碰 `current/` 和 `previous/`。
断点续传重启时 `staging/` + checkpoint 保证已完成批次不丢失；resume 不复制 current → staging
（未变更卡的图留在 current 原地，finalize 不会动它们）。

全量语境（state 丢失 / current 空 / PG 单版本）无可靠上一版本可比，deleted 集以 `current/`
磁盘实况为基准：现存文件的 dbf 基集 − 新版 dbf 集 = 已删卡（变体名归并到基 dbf；无法解析
为 dbf 的文件名保守不删），并入 deleted 走 finalize 既有清理链——全量重建后 current/ 恒等于
新版卡集 ∪ 未重渲卡（黑名单/渲染失败）的最后好图。

finalize 采用崩溃安全顺序（旧版卡图在游戏更新后不可重渲染，current/ 中途不得失守）：
1. previous/ 按转移标记 `previous/_transition.toml` 重建——同转移重跑保留已拷贝的真旧图，
   新转移清空重拷；
2. **copy**（非 move）current → previous；
3. staging → current（覆盖变更卡旧图）；
4. 已删卡的图从 current/ 移除；变更卡未再产出的变体（本次 finalize 为该卡交付过文件为前提）
   同样移除——current/ 恒等于"当前版本应有的图集"。

**增量导出**（incremental）：仅导出有变化的卡。

变化判断（四个维度，全走独立表）：
- 新卡：`dbf_id` 在上一版本 card_asset_data 中不存在
- `card_tag` 变化：同 `(dbf_id, tag_id)` 的 `value IS DISTINCT FROM`，或 tag 数量变化
- `card_text.export_text` 变化（任意 locale 的 IS DISTINCT FROM）
- `card_asset_data.m_name` 变化（任意 locale 的 IS DISTINCT FROM）

### 2a. 磁盘空间检查

渲染开始前检查 `artifacts/` 所在盘剩余空间。阈值动态计算：峰值新增占用 = staging（本批
entries）+ previous 变更集副本（同量）+ v<version> 归档（全套）——旧 current 在 finalize
期间全程在场但不新增占用；全套字节数实测自 `current/`（为空时按 entries × 兜底均值
256 KiB 估计，即首次全量场景），乘 1.1 余量；另设 10 GB 下限兜底一般 artifacts 写入。
`CARD_IMAGE_MIN_FREE_GB` 环境变量为绝对覆盖（空值视同未设）。

低于阈值 → fatal。不检查其他盘（pagefile / 游戏临时文件可能在其他盘，我们只管产出能不能放下）。

### 3. 生成渲染任务

从 `card_asset_data` 加载卡牌（dbf_id、guid、name），从 `card_set` 加载 set_id，从 `card_tag` 加载全部 tag。跳过无 guid 的卡。

**类型过滤**：跳过以下 card type（tag 202 值）——ENCHANTMENT(6)、GAME_MODE_BUTTON(12)、MOVE_MINION_HOVER_TARGET(22)、PET(45)。同时跳过 `render_blacklist.toml` 中列出的 dbf_id。

渲染参数：

| 条目 | 规则 |
|------|------|
| `cardID` | `card_asset_data.m_noteminiguid` |
| `premium` | `NORMAL`；若 `tag 12=1` 且 `(tag 1440>1 或 set_id=1453)` → `GOLDEN` |
| `width` / `height` | 固定 512 / 707 |
| `useHeroStyle` | 见下方 BG 规则 |
| `useBattlegroundsStyle` | 见下方 BG 规则 |
| `outName` | `"{dbf_id}"`；HERO 变体 → `"{dbf_id}_hero"`；战棋变体 → `"{dbf_id}_bgs"` |
| `folder` | `"export/batch_{N}_{<random>}"`（每批独立导出目录，可溯源） |
| `waitTime` | 0.1；**最后一条 5**（确保最后一张卡渲染完成后再 quit） |

### 渲染覆盖（图面文字的真实来源）

`change_card.json` 条目携带三类**覆盖值**，注入游戏进程后再渲染（AlphaTool.Pipeline）：

| 字段 | 作用 | 管线取值 |
|------|------|---------|
| `cardText` | 覆盖 dbf `TextInHand` locale string——**图上烙的是 card_text 管线的 zhCN export_text**（brace_escape 后），不是游戏原始文本 | `card_text.export_text.zhCN` |
| `tags` | 覆盖渲染所需 tag 值 | 该卡 `card_tag` |
| `text_builder_type` | 覆盖 builder（OVERRIDECARDTEXTBUILDER） | `m_cardTextBuilderType` |

因此 card_text 是 card_image 的**内容级依赖**（不只是判变信号）。导出前置端口新鲜度三查：
card_text_cs 无 pending 差异、card_text 有当前版本行、state.toml 的 `text_revision`
（导出时刻 zhCN export 指纹）与当前一致——版本匹配但指纹不匹配 = 导出后文本变过，必须重导。
| `tags` | 该卡的全部 tag：`{tagId: tagValue, ...}` |
| `dynamic` | `false` |
| `noChange` | `false` |
| `export` | `true` |

#### 渲染变体规则（优先级从高到低）

| 优先级 | 条件 | 条目数 | 参数 |
|--------|------|--------|------|
| 1 | HERO（tag 202=3） | 2 | 第 1 条 `useHeroStyle: false`；第 2 条 `_hero` 变体，`useHeroStyle: true`。不受 BG 规则影响，不产生 `_bgs` |
| 2 | set_id = 1453 | 1 | `useBattlegroundsStyle: true`（BG 原生） |
| 3 | set_id ≠ 1453 且 tag 1440 > 0 | 2 | 第 1 条 `useBGStyle: false`；第 2 条 `_bgs` 变体，`useBGStyle: true` |
| 4 | 其他 | 1 | `useBattlegroundsStyle: false`，`useHeroStyle: false` |

### 4. 分 batch

条目按 `dbf_id` 分组（同卡变体不拆分到不同 batch），每组 ≤ 1000。若总数 ≤ 1000 则为单 batch。

**幂等保证**：entries 按 dbf_id 排序生成，`split_batches` 使用确定性的贪心分组（按序填充，满 1000 开新批）。同一版本、同一组 dbf_id 始终产出相同的批次划分——同一个 dbf_id 永远落在同一个 batch index。这是 checkpoint 只需记录批次号而无需逐卡记录的前提。若此前提被打破，断点续传将不可靠。

### 5. 准备暂存目录

渲染产出写入 `staging/`，不直接写入 `current/`——保证渲染期间 `current/` 始终完整。

**staging/ 的清理策略**：

先读取 `checkpoint.toml`，对比元数据：

| 字段 | 说明 |
|------|------|
| `version_name` | 游戏版本号 |
| `core_hash` | 游戏 DLL 校验值 |
| `scope` | `"full"` 或 `"incremental"` |

- 三者全部匹配 → **续传**，保留 `staging/`（已完成批次的 WebP 不丢）
- 任一不匹配或 checkpoint 不存在 → **新跑**，清空 `staging/`

checkpoint.toml 完整格式：

```toml
version_name = "36.0.0.245258"
core_hash = "a1b2c3d4e5f6..."
scope = "full"
completed = [0, 1, 2, 3]
missing = ["63476", "63476_hero"]

[[crash_retry]]
rendering = []
unrendered = ["12345", "12346"]

[[crash_retry]]
rendering = ["111458"]
unrendered = ["111459", "111460"]
```

### 6. 渲染循环

**断点续导**：启动时加载 `checkpoint.toml`，元数据匹配后跳过 `completed` 中的批次。每个批次只要有产出（`collected > 0`）就原子写入 checkpoint——不要求 100% 收集。

**常规批次完成后**，将 `crash_retry` 中的卡编为队尾批次：
- `rendering` → 逐卡隔离（每张一个 mini batch）
- `unrendered` → 打包重试

队尾批次同样走渲染循环 + checkpoint 写入。完成后仍未产出 → 移入 `missing`。

**已见游戏进程退出码**（Windows NTSTATUS）：`0xC0000005` 访问违规、`0xC0000409`
栈缓冲溢出。判例：2026-07-21 全量导出第 4 批启动即崩（前 3 批正常），根因归为
本机硬件老化（用户归因，非卡牌数据问题）；全量完成后转增量，至今未复发。
断点续跑即愈——已产出批次在 staging/，checkpoint 判 startup_crash 后从断点继续。

**checkpoint 写入时机**：每个批次处理完后立即写（原子 `os.replace`），不等到整轮结束。蓝屏/断电最差丢当前批次中已收集但未写 checkpoint 的那部分。

所有批次 + 队尾重试全部完成后，删除游戏根目录下 `export/` 目录。

对每个 batch：
1. 若在 checkpoint 中 → SKIP
2. 创建 `export/batch_{N}_{random}/` 为本次导出目录（`N` 为批次号 1-based，`random` 为随机值防冲突）
3. 写入 `change_card.json` 到游戏根目录（`folder` 字段 = 本次导出目录路径，最后一条 `waitTime=5`）
4. 启动游戏：`Hearthstone.exe -offline -launch -autoexport -export-delay 10`，超时 600s
5. 收集 WebP：导出目录下 `*.webp` → `artifacts/card_images/staging/`，之后删除导出目录
6. 崩溃检测：检查临时目录下 `checkpoints/` 残留文件
   - 无 `checkpoints/` 目录 → **startup_crash** → fatal
   - 有残留 → 残留文件 = `rendering`，批次其余未收集 = `unrendered` → 写入 `crash_retry`
   - 无残留但游戏 crash → 整批未收集 = `unrendered` → 写入 `crash_retry`
   - 无 crash → 未收集的 = 无资源 → 直接写入 `missing`
7. **更新 checkpoint**：若 `collected > 0`，将本批次索引写入 `completed`，按上述分类写入 `missing` 或 `[[crash_retry]]`，原子写入 `checkpoint.toml`
8. 缺失 WebP 或 crash 时，保存 `Player.log` 和 `Player-prev.log` 到 `logs/card_image/v<version_name>/<run_id>/batch_{N}_{tag}.log`（tag 为 `crash` 或 `missing{count}`）。两个文件均位于 `%USERPROFILE%/AppData/LocalLow/Blizzard Entertainment/Hearthstone/`——prev 保存的是上一次启动的日志，崩溃现场可能在 prev 中
9. 清理 `change_card.json`
10. 批次间等待 10s

### 7. 目录交换

全部批次完成后，将渲染产出从 `staging/` 合并到 `current/`。覆盖三种版本变更操作：

| 操作 | `previous/` | `current/` |
|------|------------|-----------|
| 增（新卡） | 无旧版 | staging/ 新版 |
| 改（变化卡） | current/ 旧版 | staging/ 新版 |
| 删（移除卡） | current/ 旧版 | 无 |

步骤：

1. 清空 `previous/`
2. 将操作卡的旧版 WebP 从 `current/` → `previous/`。操作卡集合 = 变更卡 + 删除卡（增量导出时额外查询旧版本有、新版本无的 dbf_id）。full export 时集合即全量 dbf_ids，效果等同全部旧卡移入 `previous/`
3. 将 `staging/` 下所有 WebP 移入 `current/`
4. 删除 `staging/` 目录

若 entries 为空（增量导出无变化），跳过本步骤，`current/` 和 `previous/` 保持不动。

### 7a. 重生成队列处理

处理 `regeneration_queue.toml` 中的坏卡。

**Full 时**：直接删除 `regeneration_queue.toml`。全量已重建，队列无意义。

**Incremental 时**：

```
1. 读 regeneration_queue.toml → queue_ids
2. queue_ids -= dbf_ids  # 剔除已在增量中重渲的卡
3. if queue_ids:
      从 src.card_image.regen import regenerate
      regenerate(list(queue_ids))  # 渲染 → 直接覆盖 current/
4. 清空队列（ids = []）
```

`regenerate()` 不经过 `step_finalize_dirs`——直接将渲染产出从 staging/ 搬到 current/，不碰 previous/。坏图被覆盖不进入 diff 视图。

`regenerate()` 产运行摘要：与管线摘要同一档案 `runs/<version>_<run>.toml`（`scope = "regen"`
区分），含 core_hash / requested / skipped（PG 未找到）/ entries / collected / missing /
crash_rendering / moved / webp_count / evidence_dir——取证目录与摘要共用同一 run_id。

regen 入口有**核心一致性守卫**：计算本机游戏的活体 core_hash 与 PG 最新版本行比对，
不一致即 fatal（version 表唯一键 = version_name + core_hash，语义即防"版本号一致但核心
不同"——游戏静默更新而 version 管线未跑时，regen 不得把新核心的图烙进旧版本名下）。

队列中的卡如果在当前版本已删除（PG 中无对应 dbf_id），`load_cards()` 自然跳过——不在队列中去重。

队列文件不存在或 ids 为空 → 跳过此步骤。

### 8. 崩溃处理

游戏崩溃时，AlphaTool 的 checkpoint 机制已在 `export/checkpoints/` 中留下精确现场：

- **launch_failure**：`subprocess.Popen` 返回 None（exe 不存在、权限被拒、反病毒拦截）→ **fatal**。不可自愈，不应重试
- **startup_crash**：游戏启动但 `checkpoints/` 目录不存在 → 注入器可能破坏了启动流程 → **fatal**
- 游戏起来了但崩：按 `checkpoints/` 残留文件数量决定

崩溃批次中未收集的卡拆为两组，写入 `checkpoint.toml` 的 `[[crash_retry]]`：

| 组 | 来源 | 处理 |
|----|------|------|
| `rendering` | checkpoint 残留文件 | **不重试**——可能是肇事卡，留给人工介入 |
| `unrendered` | 批次内其余未收集的卡 | 被连累的，打包重试 |

**收敛流程**：

checkpoint 每次写入均为**全量覆盖**（tomli_w），不存在追加或旧条目不清理的问题。

1. 所有常规批次跑完后，若 `crash_retry` 中存在 `unrendered` → **先将该 `unrendered` 从 checkpoint 中清空**（这些卡即将进入队尾批次，清空后若蓝屏则 pipeline 重跑时会当作未完成批次重新渲染，不丢数据），然后编为队尾批次打包重试
2. 重试成功 → 不作额外操作（`unrendered` 已在步骤 1 清空）
3. 重试崩溃：
   - 能定位肇事卡（checkpoint 残留）→ 肇事卡写入新的 `rendering`，其余 `unrendered` 留空（下次收敛继续）或重新编入队尾
   - 无法定位 → 全体进 `rendering`
4. 回到步骤 1，直到所有 `crash_retry` 的 `unrendered` 均为空

**收敛后**：
- 若存在 `rendering` → **不删除 `checkpoint.toml`**，留给人工介入排查肇事卡
- 若 `rendering` 全空 → 正常删除 checkpoint

**收敛后**：
- 若存在 `rendering` → **不删除 `checkpoint.toml`**，留给人工介入排查肇事卡
- 若 `rendering` 全空 → 正常删除 checkpoint

```toml
[[crash_retry]]
rendering = ["111458"]
unrendered = ["111459", "111460"]

[[crash_retry]]
rendering = []
unrendered = ["12345", "12346", "12347"]
```

注意不存在 `batch_index`——`crash_retry` 只关心哪些卡要隔离、哪些要重试，不关心来源批次。

### 8a. render_blacklist.toml — 已知无法渲染的卡

手动维护的排除列表。**定性：失败报告降噪**——已知会渲染失败的卡（资源缺失、引擎 bug）
跳过渲染，免得每个版本的失败报告重复出现；它不是旧图保护机制（黑名单卡的旧图因覆盖式
finalize 语义留任，是副作用而非目的）。管道在 `generate_entries()` 中按 dbf_id 跳过。

**格式**：

```toml
[[entries]]
dbf_id = 67890
evidence = "v36.2.2.249896.248348/2026-08-20_00-13-15/batch_3_crash.log"  # 可选

[[entries]]
dbf_id = 12345
```

`evidence`（可选）：拉黑依据的取证文件，相对 `logs/card_image/` 的路径——失败运行的日志
会报出取证文件路径，从那里摘录。取证树是永久档案（目录即地址、永不覆盖、不随轮转删除），
引用方为运行摘要的 `evidence_dir` 与本字段；清理老版本取证前先对账引用，未被引用的随版本
归档/删除（人工裁决）。

**生命周期**：

- 纯手动管理——管道仅读取，不自动写入（`load_blacklist` 只读 dbf_id，其余字段透明忽略）
- 版本更新后条目不清除（若某卡在新版本中已修复，手动移除即可；带 evidence 的先看凭据）
- 不存在 `status` 字段（在列表里就是排除，不在就是不排除）

### 9. 汇总缺失文件

所有批次完成后，从 checkpoint 读取 `missing` 列表，逐条 log error（含 `outName`），汇总输出缺失总数。之后删除 `checkpoint.toml`。

这些 error 在 `card_image.log` 和 pipeline summary 中可见，供后续人工二次处理（排查原因、手动补渲、加入黑名单等）。

### 10. 写入状态

```toml
version_name = "36.0.0.245258"
core_hash = "a1b2c3d4e5f6..."
exported_at = "2026-07-07T12:00:00+00:00"
webp_count = 31830
```

## 注入检测

Pipeline 在渲染前检查游戏 DLL 是否已包含 AlphaTool：

```python
data = open(dll_path, 'rb').read()
is_injected = b'A\x00l\x00p\x00h\x00a\x00T\x00o\x00o\x00l\x00' in data
```

未注入 → 部署 `AlphaToolRuntime.dll` 到游戏根目录 + 调用 `injector.exe <游戏DLL>` 注入 Bootstrap。注入失败 → fatal。

## 日志

日志写入 `logs/pipeline/card_image.log`。fatal 级别弹出 toast 通知。

## 与其他资产的关系

| 上游资产 | 使用方式 |
|----------|---------|
| `pipeline/backup/` | 游戏文件快照 |
| `pipeline/version/` | 版本检测 |
| `pipeline/card_asset_data/` | dbf_id、guid、卡名 |
| `pipeline/card_tag/` | tag 加载 + 增量对比 |
| `pipeline/card_text/` | export_text 增量对比 |
| `pipeline/card_snapshot/` | 顺序锁（卡图在快照之后） |
| `pipeline/tag_registry/` | 顺序锁 |
| `pipeline/set_registry/` | 顺序锁 |
| `infra/paths/` | 游戏安装目录 |
