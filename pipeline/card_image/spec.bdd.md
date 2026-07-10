# card_image 验收场景

每个场景独立验证。游戏交互（`_run_one_batch`）在所有场景中 mock 掉，不启动真实游戏。文件 I/O 使用 `tmp_path`。

---

## 1. 批次拆分

### Scenario: 小输入单批次

- **Given** entries 数量 ≤ BATCH_SIZE(1000)
- **When** 调用 `split_batches`
- **Then** 返回单个批次，包含全部 entries

### Scenario: 同 dbf_id 不拆分

- **Given** 存在同 dbf_id 的变体条目（如 `"1"` 和 `"1_hero"`）
- **When** 拆分
- **Then** 两个条目在同一个批次内

### Scenario: 确定性

- **Given** 2500 个有序条目
- **When** 两次调用 `split_batches`
- **Then** 两次结果的 `[[dbf_id]]` 列表完全相同

---

## 2. 条目生成

### Scenario: 类型黑名单过滤

- **Given** card_type = 6（ENCHANTMENT）
- **When** `generate_entries`
- **Then** 返回 0 条目，`filtered_blacklist = 1`

### Scenario: 非黑名单类型通过

- **Given** card_type = 4（SPELL）
- **When** `generate_entries`
- **Then** 返回 1 条目

### Scenario: render_blacklist.toml 过滤

- **Given** card_type = 4，dbf_id 在黑名单中
- **When** `generate_entries([card], blacklist_dbf_ids={1})`
- **Then** 返回 0 条目，`filtered_bl = 1`

### Scenario: HERO 变体

- **Given** card_type = 3（HERO）
- **When** `generate_entries`
- **Then** 返回 2 条目，outName 为 `"1"` 和 `"1_hero"`

### Scenario: 酒馆战棋变体

- **Given** card_type = 4，tag 1440 = 1
- **When** `generate_entries`
- **Then** 返回 2 条目，其中之一 outName 为 `"1_bgs"`

### Scenario: 无变体默认

- **Given** card_type = 4，无可触发变体的 tag
- **When** `generate_entries`
- **Then** 返回 1 条目，outName 为 `"1"`

---

## 3. checkpoint I/O

### Scenario: 保存后再加载 — 数据完整

- **Given** 保存 checkpoint `{completed=[0,1], missing=["100"], crash_retry=[{rendering=[], unrendered=["200"]}]}`
- **When** 加载
- **Then** `completed=[0,1]`、`missing=["100"]`、`crash_retry` 包含一条 `unrendered=["200"]`

### Scenario: 元数据不匹配 — version_name

- **Given** 保存时 `version_name="v1"`，加载时 `version_name="v2"`
- **When** `_load_checkpoint`
- **Then** 返回空 dict

### Scenario: 元数据不匹配 — core_hash

- **Given** 保存时 `core_hash="hash1"`，加载时 `core_hash="hash2"`
- **When** `_load_checkpoint`
- **Then** 返回空 dict

### Scenario: 元数据不匹配 — scope

- **Given** 保存时 `scope="full"`，加载时 `scope="incremental"`
- **When** `_load_checkpoint`
- **Then** 返回空 dict

### Scenario: 文件不存在

- **Given** checkpoint.toml 路径不存在
- **When** `_load_checkpoint`
- **Then** 返回空 dict

---

## 4. 全量导出

### Scenario: 全部批次成功

- **Given** 3 个批次，所有 `_run_one_batch` 成功（创建全部 webp）
- **When** `run_render_loop` full 模式
- **Then** staging/ 下 9 个 webp，checkpoint 被删除

### Scenario: checkpoint 渐进写入

- **Given** 3 个批次
- **When** 每个批次跑完
- **Then** checkpoint 中的 `completed` 依次为 `[0]` → `[0,1]` → `[0,1,2]`

### Scenario: 断点恢复跳过已完成批次

- **Given** checkpoint `completed=[0]`，staging/ 已有批次 0 的产物
- **When** 恢复运行
- **Then** 批次 0 被跳过，批次 1 和 2 执行

---

## 5. 崩溃处理

### Scenario: mid_batch_crash 收敛

- **Given** 批次 1 中途崩溃 — 前 2 张卡已收集，第 3 张卡在 checkpoint 中有残留
- **When** 重试
- **Then** rendering 卡（202）进入 crash_retry 的 `rendering`，不重试
- **And** staging/ 下 8 个 webp（9-1 rendering）
- **And** checkpoint 保留（rendering 非空）

### Scenario: pre_checkpoint_crash 全部未收集 → 重试成功

- **Given** 批次崩溃时 checkpoints/ 为空（第一张卡之前崩溃）
- **When** 所有未收集卡编入 `unrendered` 打包重试
- **Then** 重试成功，staging/ 下 9 个 webp

### Scenario: rendering 非空 → checkpoint 不删除

- **Given** 某个批次有 rendering 残留
- **When** 收敛完成
- **Then** checkpoint.toml 保留，`crash_retry` 中 `rendering` 非空

### Scenario: 无崩溃但部分卡缺失 → 进入 missing

- **Given** 3 个批次，每个批次最后一张卡不产出 webp（无 crash）
- **When** `run_render_loop`
- **Then** staging/ 下 6 个 webp（9-3）
- **And** checkpoint 保留，`missing` 含 3 个 outName

---

## 6. 增量导出

### Scenario: 仅变更卡渲染

- **Given** `current/` 已有 5 张卡（10,20,30,40,50），仅 20 和 40 变更
- **When** `run_render_loop` incremental 模式
- **Then** staging/ 仅含 `20.webp`、`20_hero.webp`、`40.webp`
