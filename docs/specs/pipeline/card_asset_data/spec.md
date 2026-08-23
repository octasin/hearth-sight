# card_asset_data — 结构化字段展开

从 dbf.unity3d 直接读取 CARD asset，清洗（locale 展开 + Event 字段转换）后展开为 `card_asset_data` 表的列。DDL 由管线动态管理——首次运行时创建分区父表，后续版本自动新增分区 + 新列。

`card_asset_data` 按 `version_id` LIST 分区，每个版本一个子表。表损坏只影响单个分区。

> **前置依赖**：
> - `pipeline/version/` — version 行必须已存在
> - `infra/dbf/` — `read_records("CARD")` + `read_event_map()` + `read_records("CARD_SET_TIMING")`

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `version_id` | PG `version` 表 | 取最新 |
| CARD asset | `infra/dbf/` | `read_records("CARD")`，全部卡牌原始记录 |
| EventMap | `infra/dbf/` | `read_event_map()`，CARD 的 Event 字段 + CARD_SET_TIMING 事件 ID → 名称 |
| CARD_SET_TIMING | `infra/dbf/` | `read_records("CARD_SET_TIMING")`，用于计算 set_id |

## 输出 — card_asset_data 表

表结构见 `specs/schema/pg/card_asset_data.md`。DDL 由本管线动态管理。

**schema 镜像挂钩（W3 ⑨ 信任模型：变更者负责维持）**：本 step 是管线中唯一改列结构的
写者，故——运行**前置** `schema_mirror.precheck`（全库镜像对账，漂移即 fatal；
"活库中不存在该表"豁免以兼容全新库 bootstrap 与 step 顺序）；DDL 落定**后**
`schema_mirror.sync_after_ddl` 刷新 `sql/schema/` 镜像，随本 step 的提交入库，
git diff 即该次运行动态加列的审计日志。

---

## 处理流程

### 1. PG 连接

连接 PG。确保 `locale_text` 复合类型存在（`CREATE TYPE IF NOT EXISTS`）。

### 2. 版本查找

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 3. 完整性验证

```sql
SELECT COUNT(*) FROM card_asset_data WHERE version_id = %s;
```

有数据 → 跳过，正常退出。

### 4. 加载 EventMap

```python
event_map = dbf.read_event_map()
if dbf.is_error(event_map):
    fatal
```

EventMap 供步骤 6（CARD_SET_TIMING 解析）使用。

### 5. 读取并清洗 CARD 数据

调用 `dbf.read_records("CARD")` 读取全部卡牌原始记录。`dbf.is_error()` → fatal。

对每条记录执行清洗：

- **locale 字段**（dict 含 `m_locValues`）：展开为 `{locale: text}` dict，长度 ≠ 14 → fatal
- **Event 字段**（以 `Event` 结尾的 int 值）：查 EventMap 转为事件名字符串。查不到 → `"!UNKNOWN:{val}"`，log error
- **bool 字段**：保持原值（需在 int 判断之前处理——bool 是 int 子类）
- **其余字段**：保持原值

清洗后的 `(m_id, data_dict)` 列表供后续步骤使用。零行 → fatal（CARD asset 缺失）。

### 6. DDL 管理

#### 6.1 推断字段类型

遍历清洗后的 CARD 记录（最多 100 条），为每个字段确定 PG 类型。对每个字段，取第一个非 NULL 值判定：

| value Python 类型 | 判定逻辑 | PG 类型 |
|-------------------|---------|---------|
| `dict` | 所有 key 均为合法 locale 代码（enUS/deDE/…）→ `locale_text`；否则 → fatal（未知 dict 结构） | `locale_text` |
| `int` | — | `integer` |
| `str` | — | `text` |
| `None` | 跳过此行，继续找下一个非 NULL 值 | 继续采样 |

若 100 行遍历完后某字段仍全为 NULL → 默认 `text`，log warn（"字段 X 在所有采样行中均为 NULL，默认类型 text"）。

推断完成后，校验 `m_id` 字段：
- `m_id` 不在推断结果中 → **fatal**（CARD asset 无 `m_ID`，数据源异常）
- `m_id` 推断类型不为 `integer` → **fatal**（`m_ID` 非整数，格式异常）

> 推断出的 PG 类型名统一小写（`integer`、`text`、`locale_text`），与 PG `information_schema.columns.udt_name` 返回值一致，方便后续类型变更检测时直接比较。

#### 6.2 表不存在 → CREATE TABLE（分区父表）

查询 `information_schema.tables`，若 `card_asset_data` 不存在：

```sql
CREATE TABLE card_asset_data (
    version_id   INTEGER NOT NULL REFERENCES version(id),
    <c1>         <t1>,
    <c2>         <t2>,
    ...
    PRIMARY KEY (version_id, m_id)
) PARTITION BY LIST (version_id);
```

固定列为 `version_id`。动态列按字段名字母序排列，列名使用 dbf 字段名（PG 自动折为小写）。`m_ID` 字段被推断为 `m_id INTEGER` 动态列——它就是 PK 中的 `m_id`，不需要单独声明。

不建 FK 到其他表——数据来源于 dbf.unity3d 直接读取，不依赖其他 PG 表。

#### 6.2b 创建版本分区

每次写入前，确保当前版本的分区存在：

```sql
CREATE TABLE IF NOT EXISTS card_asset_data_v{version_id}
    PARTITION OF card_asset_data FOR VALUES IN ({version_id});
```

分区已存在则跳过。`ALTER TABLE ADD COLUMN` 在父表执行 → PG 自动传播到所有已存在分区。

#### 6.3 表已存在 → 漂移检测

```sql
SELECT column_name, udt_name FROM information_schema.columns
WHERE table_name = 'card_asset_data'
  AND column_name NOT IN ('version_id')
ORDER BY ordinal_position;
```

与推断出的字段集合对比（列名和推断出的 PG 类型均小写后比较）：

| 情况 | 判定 | 行为 |
|------|------|------|
| dbf 有、表无 | 新增字段 | `ALTER TABLE card_asset_data ADD COLUMN <name> <type>` |
| dbf 无、表有 | 字段已从 asset 移除 | log warn，列保留不动 |
| 同名，`udt_name` 不同（大小写不敏感） | 类型变更 | **fatal**——报出字段名、旧类型、新类型、版本号 |

`ADD COLUMN` 依次执行。全部 ADD 成功后才算 step 完成。

#### 6.4 索引确保

DDL 管理（CREATE TABLE 或 ADD COLUMN）完成后，确保名称搜索索引存在：

```sql
CREATE INDEX IF NOT EXISTS idx_card_asset_data_name_zhcn_trgm
ON card_asset_data USING gin (((m_name)."zhCN") gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_card_asset_data_name_enus_trgm
ON card_asset_data USING gin (((m_name)."enUS") gin_trgm_ops);
```

> 在 6.2 和 6.3 之后独立执行，不绑定 CREATE TABLE 路径。`IF NOT EXISTS` 保证幂等——已存在则跳过。若 `m_name` 列不存在（CARD asset 无此字段），PG 会报错 → fatal（CARD asset 不可能无 m_name，出现即格式异常）。

### 7. 解析 CARD_SET_TIMING

逻辑与 set 归属解析一致。产出 `{m_cardId: set_id}` 映射，写入独立的 `card_set` 表（非 `card_asset_data` 列）：

1. `dbf.read_records("CARD_SET_TIMING")` → `dbf.is_error()` → log error，所有卡 set_id 为 NULL
2. 按 `m_cardId` 分组，每条记录取 `m_eventTimingEvent`（事件 ID）和 `m_cardSetId`（系列 ID）
3. 用 EventMap 将 `m_eventTimingEvent` 转为事件名并过滤
4. 去重优先级：`always` 优先，次选第一个 `post_*`
5. `card_set` 分区与数据写入见步骤 9

CARD_SET_TIMING 缺失或全部出错不影响 `card_set` 写入——set_id 为 NULL 即可。

### 8. 组装写入

`columns` 列表从 `information_schema.columns` 按 `ordinal_position` 排序获取，**包含 `version_id`**（它是表的第一列）。

遍历全部清洗后的 CARD 记录，每条组装一个与 `columns` 顺序一致的 tuple：

- `version_id`：当前版本 ID
- 动态列值：从 `data[key]` 取。`locale_text` 列需将 dict 转为 14 元组（按 `LOCALES` 顺序）；NULL 值传 Python `None`

使用 `execute_values` 批量写入：

```python
columns = [row[0] for row in col_rows]  # 含 version_id
sql = f"INSERT INTO card_asset_data ({', '.join(columns)}) VALUES %s"
execute_values(cur, sql, value_tuples)
```

> 不再拼接 SQL 字符串——参数化写入由 `execute_values` 处理转义。`locale_text` 值使用 `tuple(locale_dict.get(loc, "") for loc in LOCALES)` 构造，psycopg2 自动映射到复合类型。

**入口归一**（decision 2026-08-23-cad-intake-normalization，用户裁决）：dbf 记录缺字段（取值 None）按列类型归一为空值——text→`""`、int→`0`、locale_text→全空 14 空串。替换计数按列入 error（尾部 summary 以退出码 2 露头，不阻断——外部假设断裂信号，notes/game-assumptions.md A4）。`m_cardTextBuilderType = 0` 是 default_0 builder 的真实语义、`m_textInHand` 全空是无文本卡的正常态——归一后 PG 层不再区分"缺失"与"空值"。v1–318 历史存量 NULL 不回溯不重写。

写入在独立事务内 commit（`card_asset_data` 一表一事务，见步骤 9）。失败 → rollback + raise。

### 9. set_id 写入

`set_id` 不写入 `card_asset_data` 表，而是通过独立的 `card_set` 表管理。`card_set` 表记录每个 `(version_id, m_id, set_id)` 关系，与 `card_asset_data` 分离存储。

**两表两事务**（decision 2026-08-23-card-set-two-transactions）：`card_asset_data` 提交后，`card_set`（含分区 DDL）在**第二个事务**中提交。一致性不靠事务原子性，靠**提交后计数对账**：两表同版本实存行数各自等于构造行数（1:1 构造），不等 → error（退出码 2 暴露，不炸管线——两 commit 间的崩溃窗口由步骤 10 的幂等自愈重导兜底）。`_ensure_card_set` 仅负责父表 DDL。

### 10. 完整性校验扩展

`step_check_complete` 除检查 `card_asset_data` 行数外，还需校验 `card_set` 同版本行数：`SELECT COUNT(*) FROM card_set WHERE version_id = %s`。若 `card_set` 行数不足 → 视为未完成，重新执行。

---

## 日志与错误处理

日志写入 `logs/pipeline/card_asset_data.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD asset 缺失 / EventMap 缺失 / 未知 dict 结构（非 locale dict） / 类型变更 / m_name 列不存在 |
| **error** | CARD_SET_TIMING 缺失 / Event ID 不在 EventMap / CARD_SET_TIMING 孤儿记录 / 所有 set 记录被丢弃 |
| **warn** | 字段已从 dbf 移除（列保留） / 一卡多个 post_* set_id 不同 / 字段在所有采样行中均为 NULL，默认 text |

---

## 边界情况

- **首次运行（表不存在）**：全量 CREATE TABLE + INSERT
- **版本更新、无新字段**：跳过 DDL，直接 INSERT
- **版本更新、有新字段**：ALTER TABLE ADD COLUMN，然后 INSERT。旧版本行新列为 NULL
- **dbf 字段减少**：列不动，新版本该列为 NULL，log warn
- **版本数据需重建**：需要手动 `DELETE FROM card_asset_data WHERE version_id = %s` 后重跑本管道
- **CREATE TABLE 成功但 INSERT 失败后重跑**：表已存在且为空 → 走 6.3 漂移检测（无新增列则跳过 DDL），然后重新 INSERT

## 与其他资产的关系

| 下游资产 | 使用方式 |
|----------|---------|
| `pipeline/card_tag/` | FK 引用 `card_asset_data(version_id, m_id)` |
| `pipeline/card_text/` | FK 引用 + 完整性检查；渲染时从 `card_asset_data` 读取完整 CARD 字段做 tag 解析和 builder 调用 |
| `pipeline/card_counterpart/` | FK 引用 |
| `pipeline/card_related/` | FK 引用 |
| `pipeline/card_image/` | 读取 `m_id` + `m_noteMiniGuid` + `m_name` 列 |
| web 搜索 | FROM 基表，名称/趣闻等直接取列 |

## 管道恢复策略

独立 idempotent。完整性检查基于 `card_asset_data` 的行数。需要重建时，手动 `DELETE` 同版本数据后重跑本管道。
