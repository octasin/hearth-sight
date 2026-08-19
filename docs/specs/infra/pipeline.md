# pipeline — 管道编排

定义所有管道的依赖关系和执行顺序。一次 `python -m src.run.pipeline` 跑完整个数据链路。

## 设计原则

### 每个步骤自带 idempotent

管道编排层不检查数据完整性——各步骤自己判断是否需要执行：

| 步骤 | 跳过条件 |
|------|---------|
| `backup` | `backups/.last_backup.toml` 中 version + core_hash 匹配 |
| `full_cs` | `artifacts/full_cs/version` 中 version_name + core_hash 匹配 |
| `version` | `(version_name, core_hash)` 在 PG 中已存在 |
| `card_asset_data` | `SELECT COUNT(*) FROM card_asset_data WHERE version_id = %s` > 0 |
| `card_tag` | `SELECT COUNT(*) FROM card_tag WHERE version_id = %s` > 0 |
| `card_counterpart` | `pipeline_meta` 中 version + core_hash 匹配 |
| `card_related` | `pipeline_meta` 中 version + core_hash 匹配 |
| `card_text` | `SELECT COUNT(*) FROM card_text WHERE version_id = %s` > 0 |
| `card_snapshot` | `SELECT COUNT(*) FROM card_snapshot WHERE version_id = %s` > 0 |
| `keyword_text` | `pipeline_meta` 中 version + core_hash 匹配 |
| `card_race` | `pipeline_meta` 中 version + core_hash 匹配 |
| `tag_stats` | `pipeline_meta` 中 version + core_hash 匹配 |
| `version_stats` | `pipeline_meta` 中 version + core_hash 匹配 |
| `tag_enum` | `pipeline_meta` 中 version + core_hash 匹配 |
| `card_asset_registry` | `config/card_asset_registry.toml` 存在且 metadata 匹配 |
| `tag_registry` | `config/tag_registry.toml` 存在且 metadata 匹配 |
| `set_registry` | `pipeline_meta` 中 version + core_hash 匹配 |
| `card_image` | `artifacts/card_images/state.toml` 中 `current_version` 匹配 |

跳过条件分两种模式：
- **COUNT 模式**（card_asset_data / card_tag / card_text / card_snapshot）：检测 `version_id` 下是否有数据行
- **pipeline_meta 模式**（card_counterpart / card_related / keyword_text / card_race / tag_stats / tag_enum）：通过 `pipeline_meta` 表追踪版本，TRUNCATE + INSERT 全量覆盖

### 恢复 = 重新运行

每个步骤写入时走自己的事务（commit 或 rollback），不存在跨步骤事务。中断后重新跑整条管道即可——已完成的步骤跳过，从中断点继续。

不需要 checkpoint、回滚、resume-from。

### 错误分类与传播

| 退出码 | 含义 | 编排层行为 |
|--------|------|-----------|
| 0 | 干净完成或跳过 | 继续下一步 |
| 1 | fatal——前置条件缺失、数据源不可用 | **停止管道** |
| 2 | 完成但有 errors（孤儿记录等降级处理） | 继续，汇总时标记 |

## 依赖约定

DAG 中的依赖关系分两类：

**数据依赖**：步骤 B 确实读取步骤 A 的产出（PG 表 / 文件）。漏掉会导致运行时错误。

**顺序锁（ordering guarantee）**：步骤 B 不读取步骤 A 的产出，但需要确保 A 完成后 B 才开始。用于：

- **写屏障**：`card_text` 依赖所有其他 PG 写入步骤（card_asset_data、card_tag、card_counterpart、card_related），确保前置数据完整性后再进复杂文本渲染管线。`card_snapshot` 排在 card_text 之后，确保三表全部写完后才做快照
- **末端锚点**：`card_image` 是整个管道的最后一步——声明依赖所有步骤，确保卡图渲染（耗时最长）不阻塞其他步骤，且任何前置异常能尽早暴露

代码中通过注释标记两类依赖，见 `src/pipeline/main.py` STEPS 定义。

## 步骤依赖图

```
backup ─────────────────────────────────────────────────────────┐
                                                                 │
full_cs ────────────────────────────────────────────────────────┤
                                                                 │
version ──┬── keyword_text ─────────────────────────────────────┤
          ├── card_race ────────────────────────────────────────┤
          ├── tag_enum (依赖 full_cs) ──────────────────────────┤
          ├── card_asset_data ──┬── card_tag ───────┤
          │                                  │                    │
          │                                  ├── card_counterpart ┤
          │                                  ├── card_related ────┤
          │                                  │                    │
          │                                  ├── card_text ───────┤
          │                                  │                    │
          │                                  ├── card_snapshot ───┤
          │                                  │                    │
          │                                  │             ┌─ enum_extractor
          │                                  │             ├─ game_strings
          │                                  ├── tag_registry ── strings
          │                                  │             ├─ dbf
          │                                  │             ├─ card_tag
          │                                  │             └─ tag_enum
          │                                  │                    │
          │                                  │             ┌─ enum_extractor
          │                                  │             ├─ game_strings
          │                                  └── set_registry ─ strings
          │                                                └─ dbf
          │
          ├── card_asset_registry ── [版本检测 + dbf]
          │
          └── card_image ── [末端锚点]
              依赖关键步骤，确保最后一个执行
```

## 步骤注册表

代码中的实际定义（`src/pipeline/main.py`）：

```python
STEPS = [
    ("backup",           "backup",           [],                                                          "src.pipeline.backup"),
    ("full_cs",          "full_cs",          [],                                                          "src.pipeline.full_cs"),
    ("version",          "version",          [],                                                          "src.pipeline.version"),
    ("keyword_text",     "keyword_text",     ["version"],                                                 "src.pipeline.keyword_text"),
    ("card_race",        "card_race",        ["version"],                                                 "src.pipeline.card_race"),
    ("tag_enum",         "tag_enum",         ["version", "full_cs"],                                      "src.pipeline.tag_enum"),
    ("card_asset_data",  "card_asset_data",  ["version"],                                                 "src.pipeline.card_asset_data"),
    ("card_tag",         "card_tag",         ["version", "card_asset_data"],                               "src.pipeline.card_tag"),
    ("tag_stats","tag_stats",["card_tag"],                                                 "src.pipeline.tag_stats"),
    ("version_stats",    "version_stats",    ["version", "card_asset_data"],                              "src.pipeline.version_stats"),
    ("card_counterpart", "card_counterpart", ["version", "card_asset_data"],                               "src.pipeline.card_counterpart"),
    ("card_related",     "card_related",     ["version", "card_asset_data"],                               "src.pipeline.card_related"),
    ("card_text",        "card_text",        ["version", "card_asset_data", "card_tag",
                                              "card_counterpart", "card_related"],                         "src.pipeline.card_text"),
    ("card_snapshot",    "card_snapshot",    ["version", "card_asset_data", "card_tag",
                                              "card_text"],                                               "src.pipeline.card_snapshot"),
    ("card_asset_registry",    "card_asset_registry",    ["version"],                                                  "src.pipeline.card_asset_registry"),
    ("tag_registry",     "tag_registry",     ["version", "card_asset_data", "card_tag",
                                              "full_cs", "card_text", "tag_enum"],                        "src.pipeline.tag_registry"),
    ("set_registry",     "set_registry",     ["version", "full_cs"],                          "src.pipeline.set_registry"),
    ("card_image",       "card_image",       ["backup", "version", "card_asset_data", "card_tag",
                                              "card_text", "card_snapshot", "tag_registry",
                                              "set_registry"],                                             "src.pipeline.card_image"),
]
```

格式：`(name, display_name, dependencies, module_path)`。共 18 步。

`card_text` 和 `card_image` 的依赖列表中部分为顺序锁（不读其产出），部分为数据依赖（真读 PG/文件）。具体哪些是数据依赖见代码中对应 pipeline 的实际查询。

## 日志

管道日志按运行分目录：`logs/pipeline/<YYYY-MM-DD_HH-MM>/`，包含编排器日志和所有 step 日志。每轮运行结束后自动轮换，保留最近 5 次。

## 退出码约定

`ErrorTracker` 中的退出码语义（`src/infra/logging.py`）：

| 方法 | 退出码 | 语义 |
|------|--------|------|
| `summary_and_exit()` — error_count == 0 | 0 | 干净完成 |
| `summary_and_exit()` — error_count > 0 | 2 | 完成但有 errors |
| `fatal()` | 1 | 致命错误，管道不可继续 |
