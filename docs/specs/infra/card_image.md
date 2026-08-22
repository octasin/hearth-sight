# infra/card_image — 卡图渲染引擎

从 PG 加载卡牌数据 → 生成渲染条目 → 通过注入后的 Hearthstone.exe 渲染 WebP 卡图。

管线（`pipeline/card_image`）和手动重生成（`run/regen_cards.cmd`）共享此引擎。引擎不感知管线概念（version、scope、state.toml、previous/ staging/）。

## 目录

```
src/card_image/
  entries.py    # 数据加载 + 条目生成（Card/Entry 类型、变体规则）
  render.py     # 注入检查 / 分批 / 渲染循环 / checkpoint / 黑名单
  regen.py      # regenerate(dbf_ids) — 独立单批渲染，不依赖管线
```

## 浏览器缓存（方案 A，2026-08-05）

`/images/` 响应经中间件加 `Cache-Control: public, max-age=31536000,
immutable`；全部图片 URL 带 `?v=<version_name>` 版本戳——版本变 URL 变
自动拉新，版本不变零额外请求，长缓存因此安全且最优。前端 5 文件 11 处
经 `HS.imgUrl()` / `_imageVersion` 接线。**约定**：浏览历史版本数据时
URL 仍用**最新**版号——卡图永远是最新渲染，不随数据版本变化（用户
强调，2026-08-05）。

## 输入 → 输出

```
card_asset_data (PG) + card_tag (PG)
        │
  load_cards() → [Card]
        │
  generate_entries() → (entries, type_blacklist_count, blacklist_count)
        │
  split_batches() → [[Entry]]
        │
  run_render_loop() / regenerate() → staging/*.webp
        │
  搬运到 current/
```

渲染过程依赖：
- `tools/bin/injector/injector.exe` + `tools/AlphaToolRuntime`（DLL 注入）
- 游戏安装目录下的 Hearthstone.exe（-offline -launch -autoexport）

## 数据类型

### Card

```python
@dataclass
class Card:
    dbf_id: int
    guid: str          # m_noteminiguid → change_card.json 的 cardID
    set_id: int | None
    tags: dict[str, int]  # {tagId: tagValue}，string key 全用 tag ID
    card_type: int        # tag 202 的值
    export_text_zhcn: str
```

### Entry

```python
@dataclass
class Entry:
    cardID: str
    premium: str          # "NORMAL" | "GOLDEN"
    width: int            # 512
    height: int           # 707
    useHeroStyle: bool
    useBattlegroundsStyle: bool
    outName: str          # "{dbf_id}" / "{dbf_id}_bgs" / "{dbf_id}_hero"
    folder: str
    waitTime: float
    tags: dict[str, int]
    dbf_id: int
```

`outName` 最终对应 `current/{outName}.webp`。

## entries.py — 数据加载与条目生成

### load_cards(conn, version_id, dbf_ids)

从 PG 加载指定 dbf_ids 的 Card 列表。

输入：PG 连接、version_id、dbf_id 列表
输出：Card 列表（按 dbf_id 排序）

规则：
- 跳过 `m_noteminiguid` 为空或缺失的卡（没有 guid 无法渲染）
- 如果 dbf_id 在 `card_asset_data` 中不存在，跳过
- tags 从 `card_tag` 表批量加载（单次查询 `WHERE dbf_id = ANY(%s)`）

### generate_entries(cards, blacklist_dbf_ids=None)

将 Card 列表展开为 Entry 列表。返回 3 元组 `(entries, type_blacklist_count, blacklist_count)`：entries 列表、类型黑名单过滤数、手动黑名单过滤数。

**黑名单过滤**（按顺序）：
1. **类型黑名单**：`card_type` 属于 `{6, 12, 22, 45}`（ENCHANTMENT / GAME_MODE_BUTTON / MOVE_MINION_HOVER_TARGET / PET）→ 跳过
2. **手动黑名单**：`dbf_id` 在 `blacklist_dbf_ids` 中 → 跳过

**GOLDEN 判定**：当 `tag 12 (PREMIUM) == 1` 且 `_is_bg_card()` 返回 true 时：
- `_is_bg_card()`: `tag 1440 (TECH_LEVEL) > 1` 或 `set_id == 1453`（BG 专属扩展）

**变体规则**（优先级从高到低）：

| 条件 | 变体 | useHeroStyle | useBattlegroundsStyle |
|------|------|-------------|----------------------|
| HERO (card_type=3) | `""` + `"_hero"` | false / true | false / false |
| BG-native (set_id=1453) | `""` | false | true |
| 有 TECH_LEVEL (tag 1440>0) | `""` + `"_bgs"` | false / false | false / true |
| 默认 | `""` | false | false |

HERO 不受 BG 规则影响——即使是 BG 英雄也走规则 1。

### 变体 → change_card.json 条目对照

每个产出文件 = json 里一条 entry（`Entry` dataclass 序列化，`dbf_id` 仅为
Python 侧批处理字段**不写入** json；C# 端逐字段读回——`AlphaTool.Pipeline.cs`
`premium/width/height/useBattlegroundsStyle/useHeroStyle/outName/folder/waitTime`）。
同一张卡的多条 entry 之间只有 `outName` 和两个样式开关不同，其余字段（cardID
= guid、premium、width/height、folder、waitTime、tags）相同。

**没有卡会同时产出全部三种文件**——按卡种各走一条：

| 卡种 | entry 数 | 产出文件 ← entry 关键字段 |
|---|---|---|
| 普通卡（默认） | 1 | `{dbf}.webp` ← `outName="{dbf}", 两开关均 false` |
| **酒馆随从牌**（BG 原生非英雄，set_id=1453） | 1 | `{dbf}.webp` ← `outName="{dbf}"` **无后缀但 `useBattlegroundsStyle: true`**——文件名是普通名，内容就是 BG 样式渲染 |
| 有科技等级的非 BG 卡（tag 1440>0 且 set≠1453） | 2 | `{dbf}.webp`（两开关 false）+ `{dbf}_bgs.webp`（`outName="{dbf}_bgs", useBattlegroundsStyle: true`） |
| 英雄（tag 202=3，含 BG 英雄——HERO 优先于一切 BG 规则） | 2 | `{dbf}.webp`（两开关 false）+ `{dbf}_hero.webp`（`outName="{dbf}_hero", useHeroStyle: true`） |

酒馆随从牌行的"普通名文件 + BG 样式内容"是**有意取舍**（基础名恒存在 >
后缀样式语义；理由与双渲染否决案见
decisions/implemented/architecture/2026-08-22-card-image-base-name-invariant.md）。

完整单条 entry 示例：

```json
{"cardID": "EXAMPLE_001", "premium": "NORMAL", "width": 512, "height": 707,
 "useHeroStyle": false, "useBattlegroundsStyle": false,
 "outName": "59401", "folder": "export/", "waitTime": 0.1,
 "tags": {"202": 4, "1440": 0}}
```

## render.py — 渲染循环

### 常量

| 常量 | 值 | 说明 |
|------|-----|------|
| BATCH_SIZE | 1000 | 每批次最大 entry 数 |
| BATCH_INTERVAL | 10 | 批次间隔（秒） |
| GAME_TIMEOUT | 1800 | 单批次超时（秒，30 分钟） |

### 注入

**check_injection(dll_path)** → bool
- 调用 `injector.exe --verify <dll_path>`
- 不吞异常——exe 不存在 / 超时 / OSError 交给调用方处理

**run_injection(game_root, tracker)**
1. 验证 `injector.exe` 和 `AlphaToolRuntime.dll` 存在 → 否则 fatal
2. 复制 `AlphaToolRuntime.dll` 到游戏根目录
3. 运行 `injector.exe --verbose <game_dll>`
4. returncode ≠ 0 → fatal

### 分批

**split_batches(entries)** → [[Entry]]
- 按 dbf_id 分组（同一 dbf_id 的变体不拆分到不同批次）
- 每组 ≤ BATCH_SIZE
- 总 entry 数 ≤ BATCH_SIZE 时直接返回单批次

### 渲染循环

**run_render_loop(batches, game_root, staging_dir, tracker, checkpoint_path, version_name, core_hash, scope)** → int（总收集数）

三阶段：

**Phase 1 — 常规批次**
- 逐批执行 `run_one_batch()`
- 记录 crash（rendering / unrendered）和缺失（missing）
- 仅 `collected > 0` 时写 checkpoint（批次有产出才记录进度）

**Phase 2 — crash 重试收敛**
- 合并所有 `unrendered` 条目 → 重试一个批次
- 新 crash → 追加到 crash_retry
- 循环直到无 unrendered 或 break

**Phase 3 — 摘要**
- 打印 missing 摘要
- 有 residual issues → 保留 checkpoint
- 无 issues → 删除 checkpoint
- 清理 `export/` 目录

### 单批次执行

**run_one_batch(entries, batch_index, total_batches, game_root, staging_dir, tracker)** → (collected, rendering, unrendered)

1. 写入 `change_card.json`
2. 启动 Hearthstone.exe（-offline -launch -autoexport）
3. 等待退出（最多 GAME_TIMEOUT 秒），超时 → fatal
4. 收集 `export/` 下的 webp → 搬运到 `staging/`
5. crash 分析：
   - `startup_crash`（checkpoints 目录不存在）→ fatal
   - `mid_batch_crash`（checkpoints 目录有文件）→ 标记 rendering + unrendered
   - `pre_checkpoint_crash`（checkpoints 目录存在但为空）→ 标记 unrendered
6. 清理 JSON + export 目录
7. 保留 Player.log 副本到 `logs/card_image/v<version_name>/<run_id>/`（目录即地址，永不覆盖）

### checkpoint

**load_checkpoint(ck_path, version_name, core_hash, scope)** → dict
- 读 TOML，元数据不匹配返回 `{}`

**save_checkpoint(ck_path, ...)**
- 原子写入（tmp + os.replace）

checkpoint 仅用于管线渲染（需要断点续跑）。regenerate() 不传 checkpoint_path。

### 黑名单

**load_blacklist(path)** → set[dbf_id]
- 读 `render_blacklist.toml`，格式 `[[entries]] dbf_id = ...`

**save_blacklist(path, dbf_ids)**
- 写入 TOML

## regen.py — 重生成

### regenerate(dbf_ids)

独立于管线的单次渲染。不检查 scope、不更新 state.toml、不操作 previous/ 目录。

```
输入: dbf_ids (list[int])
  ↓
1. PG → 当前 version_id（SELECT id FROM version ORDER BY id DESC LIMIT 1）
2. load_cards(conn, version_id, dbf_ids) → cards
3. generate_entries(cards, blacklist_dbf_ids=None)
   ↑ 重生成不应用 render_blacklist（用户指定了要修的卡）
4. check_injection + run_injection（如需要）
5. split_batches → batches
6. run_render_loop(batches, ..., checkpoint_path=None)
   ↑ 不写 checkpoint（重生成不需要断点续跑）
7. staging/ → current/（只搬运本次渲染的 webp）
8. 清理 staging/
```

**不传给 render_loop 的 checkpoint_path**：手动重生成量小（几十到几百张），不需要 checkpoint 开销。

**不应用 render_blacklist**：用户手动加到队列里的卡是已知要修的，黑名单过滤反而会导致队列里的卡被跳过（用户意图矛盾）。

## 重生成队列

### 格式

`artifacts/card_images/regeneration_queue.toml`：

```toml
ids = [78155, 12345]
```

### 生命周期

- **手动编辑**：用户看到坏卡 → 加 dbf_id 到 ids
- **手动触发**：双击 `run/regen_cards.cmd` → `regenerate()` 跑完后 ids 置空
- **管线 Full**：`main.py` 删除整个文件（全量重建不需要）
- **管线 Incremental**：`main.py` 在 `step_finalize_dirs` 之后读队列，`regenerate(queue_ids - changed_ids)`，清空
- 队列里的卡如果在当前版本已不存在（删除），`load_cards()` 自动跳过，无残留

### 与管线增量的去重

```python
queue_ids = set(read_queue())
queue_ids -= dbf_ids  # 剔除已在增量中要重渲的卡
if queue_ids:
    regenerate(list(queue_ids))
```

即在增量中已属于"改"的卡走正常 finalize 流程，不走 regen。只有"不变 + 坏"的卡走 regen。
