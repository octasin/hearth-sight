# infra/pg — PG 连接与生命周期

所有需要 PG 的模块通过此模块获取连接，不直接调用 `psycopg2.connect()`。调用方只需要一个连接，不关心 PG 进程是怎么起来的。

```
infra/pg/
    ↑
    ├── pipeline/version/          (写入 version 行)
    ├── pipeline/card_raw/         (写入 card_raw 行)
    ├── pipeline/card_asset_data/  (写入 card_asset_data 行)
    ├── pipeline/card_tag/         (写入 card_tag 行)
    ├── pipeline/card_text/        (写入 card_text 行)
    ├── pipeline/card_counterpart/ (写入 card_counterpart 行)
    ├── pipeline/card_related/     (写入 card_related 行)
    ├── pipeline/keyword_text/     (写入 keyword_text 行)
    ├── pipeline/card_race/        (写入 card_race 行)
    ├── pipeline/tag_enum/         (写入 tag_enum 行)
    ├── pipeline/tag_registry/     (读取 card_asset_data + card_tag)
    ├── pipeline/card_image/       (读取 card_asset_data + card_tag)
    └── web/                       (API 查询)
```

## 配置

连接参数从 `config/pg_config.toml` 读取：

```toml
host = "localhost"
port = 5432
dbname = "hearthstone"
user = "hearthstone"
password = "…"
```

`data_dir` 按以下优先级推断：
1. `pg_config.toml` 中可选的 `data_dir` 字段
2. Windows 服务 `postgresql-x64-18` 的 `sc qc` 输出 → 提取 `-D "«path»"` 参数
3. 默认路径 `D:/app/postgresql/data`（若存在）

## 接口

### `connect()` → connection

加载配置，返回 psycopg2 连接（`autocommit=False`）。PG 未运行或参数错误时抛异常。不内置重试——调用方自己决定要不要重试。

### `get_pg_connection()` → connection

`connect()` 的别名。

### `register_types(conn)` → type

向 psycopg2 注册当前 schema 的自定义复合类型，使其能正确反序列化为 Python namedtuple。当前仅注册 `locale_text`。

**幂等**——同一进程内多次调用无副作用，psycopg2 内部走全局缓存，不会重复查询 PG 目录。

**返回值**：`locale_text` 的 namedtuple 类。调用方可用它构造复合值用于 INSERT，例如 `LocaleText(enUS=..., deDE=..., ...)`。`card_asset_data` 管线依赖此返回值。

**`connect()` 不自动调用**——保持 `connect()` 的通用性，不绑定特定 schema。调用方按需显式调用：
```python
conn = connect()
register_types(conn)
```

不是 `infra/locale_text.py` 的职责。`locale_text.py` 只定义 `LOCALES` 列表，不处理 PG 连接和类型注册。

### `is_running()` → bool

用当前配置尝试连接（`connect_timeout=3`）。只读，无副作用。

### `get_pg_connection_with_retry(logger)` → connection

`ensure_running()` + `get_pg_connection()` 的组合。适合 "我不知道 PG 有没有跑，连上就行" 的场景。

### `ensure_running(logger)` → None

确保 PG 在运行——没运行就启动。启动失败 raise `RuntimeError`。

流程：

```
is_running?  ──yes──→ return
    │ no
    ▼
detect data_dir
    │
    ▼
cleanup_stale_pid()          ← 步骤 1：主动清理残留 PID
    │
    ▼
pid alive + not accepting?   ← 步骤 2：卡死检测
    │ yes → raise RuntimeError（不自动 kill）
    │ no
    ▼
pg_ctl start                 ← 步骤 3：优先用 pg_ctl
    │
    ▼ (if fails)
net start postgresql-x64-18  ← 步骤 4：Windows 服务 fallback（需 admin）
    │
    ▼
poll is_running() 30s        ← 步骤 5：等待就绪
    │ ok → return
    │ timeout → raise RuntimeError
```

### `cleanup_stale_pid(data_dir, logger)` → bool

如果 `postmaster.pid` 引用的进程已不存在，删除 pid 文件。

**为什么在 `pg_ctl` 之前主动清理**：中文 locale 下，`pg_ctl start` 看到残留 PID 会交互式询问 "是否有 postmaster 正在运行？"，`subprocess.run()` 会挂起直到 timeout。主动清理完全规避此问题。

检测：读 `postmaster.pid` 第一行 → PID → `tasklist /FI "PID eq N"` → 进程不存在则安全删除。

### `kill_stuck_postgres(data_dir, logger)` → None

强制杀死卡死的 PG 进程并清理残留。仅在以下条件**全部满足**时才执行：
1. `postmaster.pid` 存在且 PID 可解析
2. 该 PID 进程存活
3. `is_running()` 返回 `False`（确认不是误杀正常运行）

执行 `taskkill /PID N /F` → 等待退出 → 删除 pid 文件。

**不作为 `ensure_running()` 的默认行为**：大数据库 crash recovery 可能很慢，看起来像"卡死"。自动 kill 会丢失恢复机会。需要调用方显式决策。

### `diagnose(logger)` → None

只读诊断。输出 data_dir、pg_ctl 状态、连接状态、postmaster.pid 内容、进程存活。问题标记：pid alive + not accepting → "stuck during startup/recovery"。

## 错误处理

| 场景 | 行为 |
|------|------|
| 配置文件缺失/格式错误 | raise，含具体路径和缺失字段 |
| PG 未运行且无法启动 | `RuntimeError`，含手动启动命令提示 |
| PG 卡死（alive but not accepting） | `RuntimeError`，含 `taskkill` 命令提示 |
| pg_ctl.exe 不存在 | `RuntimeError`，含预期路径 |
| data_dir 无法确定 | `RuntimeError` |
| 残留 PID 已清理 | logger.info，继续启动 |

本模块不自行调用 `sys.exit()`——把异常抛给调用方，由资产管道决定 fatal 或降级。

### 为什么不走 InfraModule 哨兵

本模块刻意**不继承** `InfraModule`，使用异常而非哨兵元组：

- PG 操作是 OS 级进程管理，不适合"数据或错误"的二元返回——`ensure_running()` 返回 `None`，`connect()` 返回连接对象
- PG 失败几乎都是 fatal 级别，调用方没有有意义的降级路径
- 失败时需要完整的 Python traceback 来排查（哨兵元组丢失调用栈）
- 跨模块调用 PG 时，异常自然向上传播，不需要手动重包装

参见 `specs/infra/base/spec.md` 中"不使用 InfraModule 的情况"。

## PG 集群参数

以下参数写入 `postgresql.conf`，在 initdb 重建时设置：

| 参数 | 值 | 原因 |
|------|-----|------|
| `data_checksums` | `on` | initdb 时启用。每次读页验证校验和，蓝屏后静默损坏立即暴露 |
| `wal_log_hints` | `on` | hint bit 变更也记 WAL，蓝屏恢复时可修复 |
| `log_checkpoints` | `on` | 记录 checkpoint 起止时间，便于排查 |

`fsync = on`、`full_page_writes = on`、`synchronous_commit = on` 均为 PG 默认值，保持不变。

## 扩展

| 扩展 | 用途 |
|------|------|
| `pg_trgm` | trigram GIN 索引，加速 `card_asset_data.(m_name).zhCN/enUS` 和 `card_text.(plain_text).zhCN/enUS` 的 ILIKE 子串搜索 |

## 蓝屏后完整性校验

每次蓝屏（或任何 PG 非正常关闭）后，启动时 PG 自动进行 WAL recovery。此后运行全量扫描即可验证数据完整性：

```sql
-- 全扫触发 data_checksums 校验，覆盖所有表
SELECT count(*) FROM card_raw;
SELECT count(*) FROM card_asset_data;
SELECT count(*) FROM card_tag;
SELECT count(*) FROM card_text;
SELECT count(*) FROM card_counterpart;
SELECT count(*) FROM card_related;
```

三条查询全部通过 → 数据可信。任何一条报 checksum 错误 → 对应 asset 不可信，需 DROP + 重新跑管道。

> 校验依赖 `data_checksums = on`。未开启时，全扫只能发现 pglz 解压失败级别的损坏，无法检测静默页损坏。

此检查可作为独立脚本或 `diagnose()` 的 `--full` 模式，由编排层在蓝屏重启后调用。

## 全局 Schema 总览

各表 DDL、列定义、索引、消费者见 `specs/schema/pg/`。

### 类型

| 类型 | 格式定义 | 说明 |
|------|---------|------|
| `locale_text` | `schema/pg/locale_text.md` | 14 locale 文本复合类型，被 `card_asset_data` 和 `card_text` 共同引用 |

### 表

| 表 | 格式定义 | 说明 |
|----|---------|------|
| `version` | `schema/pg/version.md` | 版本元数据 |
| `card_raw` | `schema/pg/card_raw.md` | 原始 CARD asset 数据（version_id, m_id, data JSONB），归档用 |
| `card_asset_data` | `schema/pg/card_asset_data.md` | CARD 展示字段展开列（m_name、m_noteminiguid 等 locale_text / 标量列） |
| `card_set` | `schema/pg/card_set.md` | 系列归属（version_id, dbf_id, set_id） |
| `card_tag` | `schema/pg/card_tag.md` | tag 独立存储 |
| `card_text` | `schema/pg/card_text.md` | 渲染后卡牌文本（locale_text 复合列） |
| `card_counterpart` | `schema/pg/card_counterpart.md` | 牌库等效 |
| `card_related` | `schema/pg/card_related.md` | 卡牌关联 |
| `keyword_text` | —（见代码 DDL） | 关键字 name + text + ref_text |
| `card_race` | —（见代码 DDL） | 种族 name |
| `tag_enum` | `schema/pg/tag_enum.md` | 枚举值 → label 翻译 |
