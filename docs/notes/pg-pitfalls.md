# PG 踩坑笔记

2026-07-25 磁盘坏扇区后全量重建四张分区表（card_asset_data / card_tag / card_text / card_snapshot）的经历。记录踩过的坑和学到的教训，供后续 PG 操作参考。

## 目录

1. [分区表](#分区表)
2. [composite type (locale_text)](#composite-type)
3. [大量数据导入](#大量数据导入)
4. [索引](#索引)
5. [数据完整性审计](#数据完整性审计)
6. [备份与恢复](#备份与恢复)
7. [psql 客户端编码（Windows / Git Bash）](#psql-客户端编码)
8. [其他陷阱](#其他陷阱)

---

## 分区表

### ALTER TABLE SET SCHEMA 只移动父表，子分区留在原地

**场景**：想通过跨 schema swap 把重建好的分区表搬回 public：

```sql
BEGIN;
DROP TABLE public.card_asset_data CASCADE;
ALTER TABLE rebuild.card_asset_data SET SCHEMA public;
COMMIT;
DROP SCHEMA rebuild CASCADE;  -- 灾难：962 个分区全被删除
```

**现象**：父表（空壳）确实移到了 public，但 320 个子分区还在 rebuild schema。`DROP SCHEMA rebuild CASCADE` 把全部数据（962 个分区 + 索引 + 37M 行）一起删了。

**根因**：`ALTER TABLE ... SET SCHEMA` 对分区表只移动父表。子分区各自独立，不跟随父表移动。

**正确做法**：

```sql
-- 方案 A（推荐）：直接在 public schema 重建，不跨 schema
DROP TABLE public.old_table CASCADE;
CREATE TABLE public.new_table (...) PARTITION BY LIST (version_id);
CREATE TABLE public.new_table_v1 PARTITION OF public.new_table FOR VALUES IN (1);
-- ...

-- 方案 B：逐分区移动
ALTER TABLE rebuild.t_v1 SET SCHEMA public;  -- × 320 次
```

**原则**：永远不要在分区表上做跨 schema 操作。在同一 schema 内重建。

### 父表 SELECT COUNT(*) 返回 0 bytes

**现象**：`pg_relation_size('card_asset_data')` 返回 0，但表有 500 万行数据。

**原因**：分区父表是空壳——数据在每个子分区中。`pg_relation_size` 只看父表自己的物理页（为空），子分区走 `pg_relation_size('card_asset_data_v320')`。`SELECT COUNT(*) FROM card_asset_data` 会路由到所有分区再汇总，所以 count 正常。

### 分区命名规范

统一用 `{table}_v{version_id}` 格式：

```
card_asset_data_v1   card_asset_data_v2   ...  card_asset_data_v320
card_tag_v1          ...
card_text_v1         ...
card_snapshot_v1     ...
```

PK 索引 PG 自动命名 `{table}_v{version_id}_pkey`。

### reltuples = -1

`pg_class.reltuples` 对分区父表返回 -1，不代表空表。用 `SELECT count(*) FROM {table}` 或 `pg_stat_user_tables.n_live_tup` 取行数估计。

### 分区裁剪的前提：必须带分区键过滤

```sql
-- 好：只扫一个分区
SELECT * FROM card_asset_data WHERE version_id = 320;

-- 坏：全扫 320 个分区
SELECT * FROM card_asset_data WHERE m_id = 7;
```

`EXPLAIN` 看 Append 节点确认是否裁剪。跨版本 m_id 查询需要独立索引（见下文）。

### PL/pgSQL function 是 optimizer 黑盒——过滤必须作参数传入

函数体对外部计划器不透明：外层 `WHERE dbf_id = ANY(...)` **不会下推**进
函数，导致全表扫描按行发生（判例 2026-08-01：card_view 函数内部再查
card_tag，50 行 ≈ 250 次独立查询 = 73.8s）。修法：过滤条件作函数参数
（`p_dbf_ids INT[]`）在函数体内生效 + 逻辑内联单条 SQL → 107ms。同日
更进一步：内联后 15+ 次 LEFT JOIN 在 320 分区上仍有每行 15 次 PK
lookup × 分区路由的固有开销 → Python batch 一次 `ANY` 拉全 + 内存缓存
拼装 → 0.7-4.5ms（生产迁移，PG 函数留 fallback）。教训：table function
当"参数化 VIEW"用可以，当"每行调一次的子程序"用是性能杀手。

### 分区表三性能杀手（2026-08-03 修复实证）

1. **`(SELECT MAX(id) FROM version)` 子查询阻止计划期裁剪**——PG 被迫对
   全部分区生成计划、执行时再逐一试探。修法：先查一次 vid 常量再入 SQL。
2. **单条 SQL 多 JOIN 极慢**——Nested Loop 每行 PK lookup × 分区路由。
   修法：主查一张表，余下用 batch `WHERE dbf_id = ANY(%s)` 二次查（28×）。
3. **关联子查询同病**——`(SELECT ct.value FROM card_tag ct WHERE
   ct.dbf_id = cr.m_id)` 每行一次 PK lookup × 分区。修法同 2。

实测修复（tags/search/sets/card_text 四 API 冷缓存）：tag editor
卡牌网格 1,420ms → 27ms（52×）、搜索主查询 314ms → 11ms（28×）、
sets 247ms → 8ms。

### 分区表救不了非分区键维度的聚合——tag_stats 物化的必要性（两次实测）

分区裁剪只优化分区键方向。趋势图场景恰是反方向：`WHERE tag_id = X` 跳过
version_id、需触全部分区。两次实测（322 版本 / 3,250 万行 / 10.5 万对 tag_stats）：

| 场景 | card_tag 直查 | tag_stats | 倍率 |
|---|---|---|---|
| 单 tag 跨全版本（趋势图实际场景，2026-08-22 复测） | 230-267ms | 0.5-1.7ms | ~150-500x |
| 单版本全 tag 聚合（同日） | 235-242ms | 5.6-6.6ms | ~40x |
| 全版本全 tag 聚合（同日） | 2,531-2,556ms | 49-51ms | ~50x |
| 同上（2026-07-25 首测，历史数字） | 17,800ms | 66ms | 269x；单 tag 场景当日 2,800-3,700ms（1000x+） |

机制（2026-08-22 EXPLAIN 实证）：每分区自带 `(version_id, tag_id)` 索引，
分区键在分区内是常量，PG 18 可对 `tag_id = X` 走每分区 Index Only Scan +
Parallel Append——这是今日 230ms 与 7-25 秒级差异的来源（倍率随计划/环境
浮动，7-25 首测更慢）。**必要性锚在绝对延迟而非倍率**：交互 API 要毫秒级，
直查的百 ms~秒级不可用；物化表 8-10MB 换 1-50ms，且省掉全库重复聚合。
反向索引 `(tag_id, version_id)` 未建——32M 行 × 322 分区 = 额外整组 btree，
有 skip scan 后更无必要。

（首测出处：2026-07-25 tag_stats 必要性实验，memory
project_tag_version_count_necessity.md；复测为回填该结论时用户要求实测
——数字不做亲验不入档。）

### 动态分区创建模板

管线代码中，每次写入前确保分区存在：

```python
cur.execute(
    f"CREATE TABLE IF NOT EXISTS {table}_v{version_id} "
    f"PARTITION OF {table} FOR VALUES IN ({version_id})"
)
```

`IF NOT EXISTS` 保证幂等。分区已存在 → 跳过，新版本 → 自动建。

---

## composite type (locale_text)

### register_composite 不调用 → JSONB 存成字符串

**场景**：从 card_asset_data 读数据构建 card_snapshot JSONB。代码用 `SELECT *` 读 locale_text 列。

**不注册的行为**：

```python
# 忘记调用
# psycopg2.extras.register_composite("locale_text", conn, globally=True)

cur.execute("SELECT * FROM card_asset_data WHERE version_id = 1")
row = cur.fetchone()
# row[3] = "('Fireball','Feuerball',...,'火球术')"  ← 字符串，不是 namedtuple
json.dumps(card_dict)  # → JSONB 中存成字符串 "('Fireball',...)"
```

**注册后的行为**：

```python
psycopg2.extras.register_composite("locale_text", conn, globally=True)

cur.execute("SELECT * FROM card_asset_data WHERE version_id = 1")
row = cur.fetchone()
# row[3] = locale_text(enUS='Fireball', deDE='Feuerball', ..., zhCN='火球术')
# hasattr(row[3], '_fields') == True
dict(zip(LOCALES, row[3]))  # → {'enUS': 'Fireball', ..., 'zhCN': '火球术'}
```

**恢复时的连锁反应**：如果 JSONB 中 locale_text 存成了字符串，`recover.py` 恢复时做 `lc.get(loc, "")` 会炸——`'str' object has no attribute 'get'`。

**规则**：任何从 PG 读 locale_text 列并用 `SELECT *` 的代码，必须在 connect 后立即 `register_composite`。也可以通过指定列名 + 显式展开来规避：

```sql
SELECT m_id, m_name ->> 'enUS', m_name ->> 'zhCN', ... FROM card_asset_data
```

### COPY FROM CSV 不支持 composite type

**场景**：尝试用 `COPY ... TO CSV` dump + `COPY ... FROM CSV` restore card_asset_data 表。

**现象**：PG crash（非报错，直接 crash）。`COPY FROM` 解析 locale_text 的 CSV 表示 `("Fireball","Feuerball",...)` 时崩溃。

**教训**：含 composite type 的表不要走 CSV dump/restore。要么用 `pg_dump --format=custom`，要么从原始数据源重新导入。我们这个案例中从 XML/dbf 重导比从 CSV 恢复更快且更可靠。

### SQL 手查按语言筛选：label ->> 'zhCN'（操作符，jsonb 同构）

**场景**：psql / SQL 手查按中文筛选 locale_text 列（如 tag_enum.label）。

- **标准写法（2026-08-23 起全仓唯一）**：`label ->> 'zhCN' LIKE '%英雄%'`——
  locale_get 操作符（`sql/functions/locale_get.sql`），
  与 jsonb `->>` 同构：单引号 locale、免括号、未知 locale 返回 NULL。生产代码
  同此写法，verify_repo 门禁 check_locale_dot_paths 拦截点路径回潮。
- 历史判例（点路径时代，写法已废）：`(label)."zhCN"` 字段名必须双引号——
  未加引号被折叠小写报 `在数据类型 locale_text 中未找到字段 "zhcn"`
  （2026-08-20 实测），单引号则成字符串字面量（2026-08-22 实发）。字段名
  小写化方案实测为陷阱反转（按外部惯例写 `"zhCN"` 照炸）被否，改操作符消除
  （decision 2026-08-23-locale-text-arrow-operator）。
- 裸 `label LIKE ...` 报 `操作符不存在: locale_text ~~ unknown`；`label::text
  LIKE` 能跑，但匹配的是全 14 语言打包串（搜 `Hero` 同样命中），只能当全局
  模糊搜索用。

```sql
SELECT value, label ->> 'zhCN' FROM tag_enum
WHERE enum_class='TAG_CARDTYPE' AND label ->> 'zhCN' LIKE '%英雄%';
-- 3|英雄  10|英雄技能  24|英雄伙伴
```

---

## 大量数据导入

### ON CONFLICT DO NOTHING 是续跑的生命线

32M 行 card_tag 导入如果中途崩溃，没有 `ON CONFLICT DO NOTHING` → 需要手动排查哪些行已插入 → 要么全删重导，要么写复杂去重逻辑。

有 `ON CONFLICT DO NOTHING` → 崩溃后直接重跑，已插入的行自动跳过。

### TRUNCATE + INSERT vs INSERT ON CONFLICT

| 表 | 模式 | 原因 |
|----|------|------|
| card_tag | INSERT (skip if exists) | 32M 行 × 320 版本，保留历史不覆盖 |
| card_text | DELETE + INSERT | 每卡一行 × 320 版本，渲染逻辑可改进需覆盖 |
| card_asset_data | INSERT (skip if exists) | 数据来源多样（XML/dbf），保留历史 |
| card_snapshot | INSERT ON CONFLICT DO NOTHING | 从三表构建，幂等 |

**选择依据**：需要覆盖重算的用 DELETE + INSERT；只需要追加的用 INSERT skip。

### 不要用 execute_values 的 page_size 参数除非必要

`execute_values` 默认一次性提交所有行。加了 `page_size=1000` 会把 32M 行拆成 32,000 次 round-trip——虽降低内存但大幅增加网络开销。除非确实 OOM，否则默认行为更快。

### 导入后立即 COMMIT 而非依赖 autocommit

```python
try:
    execute_values(cur, sql, rows)
    conn.commit()          # ← 关键
except Exception:
    conn.rollback()        # ← 关键
    raise
```

不显式 commit → 连接关闭时可能自动 rollback → 数据丢失。显式 commit + rollback 保证确定性。

---

## 索引

### CREATE INDEX ON ONLY 不传播到已有分区

```sql
-- 错误（对已有分区的表无效）
CREATE INDEX ON ONLY card_asset_data USING gin ((m_name)."zhCN" gin_trgm_ops);

-- 正确：不加 ONLY，PG 自动在所有已有分区上建
CREATE INDEX IF NOT EXISTS idx_name ON card_asset_data USING gin ((m_name)."zhCN" gin_trgm_ops);
```

`ON ONLY` 仅在父表建索引标记，不传播到各子分区。后续新增的分区会自动继承（通过父表索引定义），但已有分区需要手动 `CREATE INDEX ON card_asset_data_v{id}`。

**验证**：`pg_indexes` 查各分区是否都有对应索引。

### 数据导入完再建索引

边插边建索引 → 每 INSERT 一行都维护 B-tree → 比导入后并发建慢很多。大数据量（30M+ 行）的正确顺序：

1. 建表（含 PK）
2. 导入全部数据
3. 建二级索引（可多个并发 `CREATE INDEX CONCURRENTLY`）

### GIN trigram 索引大小

card_asset_data 上 zhCN + enUS 两个 GIN trigram 索引，对 5M 行约占 200-300MB 每个。建索引前确认磁盘空间。

### 索引校验发现损坏的两种方法

```sql
-- 方法 1: amcheck（btree 专用）
SELECT bt_index_check('card_asset_data_v320_pkey');

-- 方法 2: seqscan count 对比（通用）
SELECT count(*) FROM card_asset_data_v320;
```

`bt_index_check` 快但不覆盖 GIN。seqscan 慢但通用。`src/infra/pg.py` 的 `_verify_indexes` 两种都跑。

---

## 数据完整性审计

### 不能用肉眼——系统性逐分区对比前后邻居

**案例**：disk crash 后最初只发现 3 个明显坏分区（v130 空、v170 空、v179 截断）。系统性审计（每分区行数 + 大小 + 相邻对比）后发现至少 7 个更多受损分区。

**审计 SQL 模板**：

```sql
SELECT
    relname,
    pg_relation_size(relname::regclass) AS size_bytes,
    (SELECT count(*) FROM card_asset_data WHERE version_id =
        regexp_replace(relname, '^card_asset_data_v', '')::int
    ) AS row_count
FROM pg_class
WHERE relname ~ '^card_asset_data_v\d+$'
ORDER BY relname;
```

**异常检测阈值**：
- 行数 0 → 确定损坏（分区创建后从未成功写入）
- 大小比前后邻居低 > 15% → 可疑（写入截断）
- 行数比前后邻居变化方向不符合预期（card_asset_data 只增不减）→ 可疑

### 元数据与数据的一致性

`pg_class.reltuples` / `pg_stat_user_tables.n_live_tup` 是估算，不是精确值。审计时用 `SELECT count(*)` 确认实际行数。`ANALYZE` 可更新统计信息但不保证精确。

---

## 备份与恢复

### card_snapshot 作为互为备份档案

概念：`card_snapshot` 存 `{card, tags, text}` 完整快照，与三表互为备份。

- 三表有数据 → 构建 snapshot
- Snapshot 有 + 三表缺 → 从 snapshot 恢复
- 双方都有但行数不一致 → 报 WARN，不自动覆盖

`recover.py` 按版本逐行对比，自动修复缺失。不在管线中自动执行（用户明确反对——快照不应在 main.py 无感知地运行）。

### 恢复脚本 vs 管线代码

恢复脚本（`lab/sandbox/restore_*.py`）是一次性灾难恢复工具，不走管线框架。它们直连 PG、读原始数据源（XML/backup dbf）、不经过 ErrorTracker。

管线代码是常规版本更新的增量路径——只处理最新版本，利用幂等检查跳过已有数据。

### 不要混用恢复脚本和管线

恢复脚本可能 TRUNCATE + INSERT 覆盖数据（如 card_text），而管线 INSERT skip 期望数据不存在。恢复完 → 管线检测到已有数据 → 跳过 → 版本不一致。

**规则**：恢复脚本跑完后，下一次管线必须识别为"新版本"（新的 version_id / core_hash），否则不会触发写入。

### SERIAL 序列脱同步：手动 INSERT 指定 id 后 nextval 撞主键

序列默认值只在**不指定 id 的插入**时被消费；手动指定 id 完全绕过序列，序列
不随动。一旦手插 id ≥ 序列当前位置，下一次自动分配返回已占用值 →
`duplicate key violation` 管线崩溃（2026-08-22 回滚沙箱当场复现：序列停在 4，
手插 id=5，下一次自动分配即撞）。

**修复**：`SELECT setval('version_id_seq', (SELECT MAX(id) FROM version));`

**本仓暴露面**：`version` 是全库唯一带序列的表（其余表显式 id 无默认值）；
管线 `version/main.py` 的 INSERT 不指定 id，正常路径免疫——**唯一触发方式是人
对 PG 手动插 version 行**。

**最高危流程：撤销最新版本重新导入**。撤销 = 删最新 version 行（级联清分区）；
此时若为保住 version_id 引用稳定性而**手插回原 id**，正是绕过序列的操作——
序列还停在删除前的位置，之后的自动插入随时撞键。要么手插后立刻 `setval`
对齐，要么别指定 id 让序列自增（代价是 version_id 出现空洞）。PG 表大面积
改造/恢复期间同理——任何带 id 的手工补行之后都要对齐序列（用户早期多次踩坑
的经验总结；2026-08-05 version 表 MAX=320/last=319 事故细节仅旧会话自述）。

---

## psql 客户端编码（Windows / Git Bash）

### Git Bash 里 `-c` 带中文：argv 被 Windows ANSI 代码页转成 GBK

**约定**：Git Bash 手查 PG，含中文的 SQL 一律走 **stdin**（heredoc / 管道）或
UTF-8 `.sql` 文件 `psql -f`；**不要用 `-c` 挂中文**。否则服务器收到的是经
Windows ANSI 代码页（ACP=936，即 GBK）转码的参数字节，报
`错误: 无效的 "UTF8" 编码字节顺序: 0xd0 0xdb`——报错发生在服务器侧、字面
指向编码而非用法，极易误判为库/数据编码问题（2026-08-20 ⑪ 诊断实录即被此
逼去 enUS 纯 ASCII 绕行）。

**根因**（2026-08-20 实测定位）：原生 psql.exe 的命令行参数经系统 ANSI 代码页
转码。bash 中字节是正 UTF-8（`英雄` = `e8 8b b1 e9 9b 84`），到 psql argv 变
GBK（`雄` → `d0 db`）；与 `LANG=C.UTF-8`、控制台 `chcp 65001` 均无关。
`client_encoding` 未设时默认取库编码（UTF8），GBK 字节被原样直通服务器。

**通道判定**（tag_enum zhCN `LIKE '%英雄%'` 实测）：

| 通道 | 判定 |
|---|---|
| `-c '...中文...'` | ✗ 上述报错 |
| heredoc / 管道进 stdin | ✓ 零配置——字节原样直通，client_encoding=UTF8 恰好匹配 |
| UTF-8 文件 `psql -f` | ✓（长查询首选） |
| `-c` + `PGCLIENTENCODING=GBK` | ✗ 输入侧修好，但结果集被转成 GBK，UTF-8 终端乱码——只修一头 |
| Python psycopg2 参数化 | ✓，scripts/ 长期工具走此（src 管线现状） |

交互式 mintty 会话未实测；与管道同走 stdin 字节通道，预期一致。

---

## 其他陷阱

### Windows 文件系统与 PG 数据目录

`D:\app\postgresql\data\` 是 PG 数据目录。`chkdsk D: /r` 扫描坏扇区时 PG 必须停止——否则 shared buffer 中的脏页可能在扫描中被损坏。

**操作顺序**：
1. `pg_ctl stop`
2. `chkdsk D: /r`
3. `pg_ctl start`
4. `check_pg.cmd` 验证所有表

### JSONB key 名冗余

`card_snapshot.data` 中 key 名如 `text_builder_type` / `raw_text` / `html_text` 等每行重复 → 磁盘开销。但 PG 的 TOAST 机制会自动 LZ4 压缩 JSONB > 2KB 的值，实际压缩比 ~2-3x。不需要自己引入 MessagePack + zstd（会牺牲纯 SQL 恢复能力）。

### FK 不要盲目保留

`card_asset_data` 原 DDL 有 `FOREIGN KEY (version_id, m_id) REFERENCES card_raw`。但 hsdata XML 导入的历史版本（v1-v318）不在 `card_raw` 中 → FK 会阻止 INSERT → 必须删除。

**规则**：FK 只建在"数据一定存在"的表之间。异构数据源（部分版本走 A、部分版本走 B）不要建 FK。

**连带规则（2026-07-13 迁移判例，2026-08-22 回填）**：DROP CASCADE 只跟随
库中**实际存在**的 FK——spec DDL 里有 FK 不等于库里有（上述 FK 即被删除）。
假设 CASCADE 会清掉子表之前，先查 `pg_constraint` 实际 FK；当年 spec 有 FK、
实库无，CASCADE 后子表残留需手动 DROP。

### 手动 DDL 用 `-U postgres` → 属主错位 → information_schema 盲区（2026-08-25 判例）

**场景**：按 sql/README 手动 DDL 规矩用 psql 建表，习惯性 `-U postgres`——表属主成
postgres，而应用连接（`config/pg_config.toml`）是 hearthstone 用户。

**现象**：`scripts/verify_schema.py --sync` 生成的镜像**缺 PRIMARY KEY 行**（列正常）。
`fetch_constraints` 走 information_schema（table_constraints / key_column_usage），
这些视图按属主/权限过滤——postgres 属主的表对 hearthstone 连接不可见；而
`fetch_tables` 走 pg_class 不受影响。`pg_constraint` 直查约束完好，极易误判为
catalog 损坏。

**修复**：`ALTER TABLE <t> OWNER TO hearthstone;`（必须 postgres 超级用户执行——
hearthstone 对他人属主表无权 ALTER），再 `--sync`。

**规则**：手动 DDL 一律以 hearthstone 身份执行（`psql -U hearthstone`，本地 trust
免密），勿用 postgres。镜像生成后核对约束行在场。

### information_schema 查询必须带 table_schema 限定

`WHERE table_name='xxx'` 不带 schema 过滤时，**不同 schema 的同名表会一起返回**，
行数翻倍/列名重复出鬼数字。两次实证：2026-08-22 本库 `test_restore` schema
残留旧结构 `card_asset_data`（29 列）与 `public` 的（28 列）求和成 57 行/29
distinct，曾被误读为"分区表每分区返回一行"（旧会话同款陷阱，跨 schema 重建
时期的疑似同因——归因为分区属 L3 推断，未复验；分区父表实测每列恰一行，
DROP COLUMN 也干净传播）。

**规则**：查 catalog 一律 `AND table_schema='public'`（或显式 pg_attribute
JOIN pg_namespace）。恢复/重建测试留下的同名 schema 是这种鬼数字的常驻来源
——test_restore 已于 2026-08-22 整 schema 清除（含 card_asset_data/card_tag/
card_text 三张旧结构表）。

### _discover_user_tables 排除分区子表

`pg_catalog.pg_tables` 列出所有表（含分区子表），导致 `check_pg.cmd` 对同一数据做 320 遍全表扫描。

修复：改用 `pg_class` + `NOT c.relispartition` + `relkind IN ('r', 'p')`。

```sql
SELECT c.relname FROM pg_class c
JOIN pg_namespace n ON c.relnamespace = n.oid
WHERE n.nspname = 'public'
  AND c.relkind IN ('r', 'p')
  AND NOT c.relispartition
ORDER BY c.relname;
```

### pg_get_functiondef 返回规范形，不能与源文件做文本 diff

（2026-08-20，⑩ apply 脚本实测）`pg_get_functiondef()` 输出与 CREATE 语句原文**必然
字节不同**：补 schema 限定（`public.`）、类型改规范名（`INT`→`integer`）、`$$` 分隔符
改 `$function$`、子句重排（`RETURNS/AS/LANGUAGE` 顺序）。语义相同的函数定义，源文件
与库内取出值 diff 恒报差异——比较定义一致性必须在库内做（如事务内试执行后取规范形
前后比对再回滚，见 `scripts/apply_sql_functions.py`）。

## 内存损坏机器的 invalid page 事件协议

**背景（2026-08-21，一天四起）**：本机（用户口述：memtest86 普通测试过、压力测试出错，
蓝屏频发，暂不换机）在 shared_buffers/RAM 层产生活跃损坏。证据链：同日四起
`DataCorrupted: invalid page`，其中三起重启即愈（内存态），第四起出现在**刚写入的新堆页**
（card_text_v322，DELETE+INSERT 后几分钟）——`data_checksums=on` 只防存储层损坏，防不了
RAM 在写盘前把数据搞坏（坏数据带着合法 checksum 落盘，页头坏才报 invalid page）。

**协议（用户裁决 2026-08-21）**：

1. 遇 `DataCorrupted`/`invalid page` → **停 PG 写入操作**，通知用户重启
2. 重启后复验：坏关系 detoast 探针 + 行数对账；受污染的可再生数据（card_text 等）重跑管线即愈
3. 判别试验：重启后仍复现 = 真盘损（另一条路）；重启即愈 = 内存态（本机常态）

**第 5 起战例（2026-08-23，已定论）**：card_asset_data_v201 block 3384，与前四起
不同**无蓝屏伴随**，曾因此挂"磁盘边缘扇区 vs 内存驻留"未定论。用户证词定案：
事发时立即关 zcode 并正常关机（无蓝屏、无崩溃断电），重启后 v201 全扫 24461 行
通过、与 card_set 对齐——按判别试验落**内存态**：磁盘物理坏块与"重启后同一
block 读取通过"直接矛盾（坏块不会自己好），损坏页未落盘。SMART 计数器取证
（管理员权限）不再必要。遗留小注：该起错误未出现在 PG 服务器日志（日志中
invalid page 仅 2026-07-25 两起）——08-21 四起同样不在，stderr 路由/轮转未查，
不挂案。

**第 6 起战例（2026-08-25，已定论）**：card_tag_v322 block 561（堆页——错误 filenode
即堆文件本身，重启前 COUNT 顺序扫同错复现；搜索 API 的 hop 链查询踩中）。重启后即愈：
COUNT 258,020 行通过（邻居 v321 258,036 量级吻合），磁盘文件 mtime 仍为 08-19 未动——
按判别试验落**内存态**。本起把复验升级到**值级**：DETACH 旧分区改名留档（不直接 DROP，
保对账证据）→ 单步重跑 card_tag 管线（`step_check_complete` 见行即跳过，必须先清掉旧
分区才会真正重写；新分区 4 个索引由父表 ON ONLY 索引自动继承，含 dbf_id_idx）→ 双向
EXCEPT ALL 对账 **0/0**——旧落盘值与源文件重算完全一致，读路径缓冲损坏未污染磁盘值
（对照 08-21 第 4 起写路径污染形态）。对账一致后 DROP 留档表。附带发现：①错误同样未进
PG 服务器日志（连续第 2 起，遗留小注升级）；②单步启动器 `src/run/{card_tag,card_text,
version,card_counterpart,card_related,full_cs}.py` 6 个全是 `from src.pipeline.X import
main` 绑到**同名子模块**，`main()` 必炸 TypeError（card_asset_data.py 深路径写法独好，
无人单步跑过故未暴露）——当日已修：7 个统一包级 `from src.pipeline.X import run`，
`python -m src.run.card_tag` 无害空跑实证（Already complete 路径，exit 0）；
③card_snapshot_v322 属主为 postgres（08-21 手工补分区遗留），snapshot 对账路径被挡——
本起 DETACH 留档路径绕开；当日已修（postgres 执行 ALTER TABLE ... OWNER TO hearthstone，
全库属主审计恰此表 + 其 PK 索引两件，修后 0 异属主、hearthstone 可读 35713 行、
verify_schema 0 违规）。

**方法论**（本次四起事件的取证工具箱）：

- 定位关系：`pg_class` 按 oid 查（错误信息给 `base/16385/<oid>`）
- 复现探针：对坏关系做强制 detoast（`SELECT count(*) FROM (SELECT textsend(col::text) ...) s`）
- 全库扫描：`count(*)` 不读 TOAST、amcheck 不覆盖 TOAST、`convert_to(x,'UTF8')` 同编码
  为 memcpy 不校验——有效形态是 `textsend()` bytea 通道 + 客户端逐行 decode
  （判例脚本：lab 时代 scan_encoding_full.py，143s 全库 14GB）

### recover.py 不建快照分区，删分区后恢复会 CheckViolation

（2026-08-21 v322 重建实测）删 `card_snapshot_v322` 后跑 `recover`，INSERT 报
"没有为行找到关系 card_snapshot 的分区"——card_asset_data/card_text 管线各建自己的
分区，recover 只写不建。手工补：`CREATE TABLE card_snapshot_v<id> PARTITION OF
card_snapshot FOR VALUES IN (<id>)` 再跑 recover。（候选改进：recover 建分区后随
DELETE+INSERT 全量重建路径一起机制化。）

### 表损坏 vs 索引损坏：判别探针与修复路径

损坏发生在 8KB 页级、与列类型无关，`data_checksums` 在**读时**校验。判别用
COUNT 探针：**顺序扫（`SELECT COUNT(*)`）能过、走索引的查询挂 = 索引损坏**
（错误形如"目标块超出范围"）→ `REINDEX` 即愈，**不要**误 drop 重导；
**COUNT 本身挂**（`invalid page in block N`）= 表数据页损坏 → 管线可再生的表
（card_asset_data/card_tag/card_text 等）drop+重跑；不可再生的（version/
tag_enum 等依赖外部文件）才考虑 `zero_damaged_pages=on` 抢救（superuser、
坏页清零永久丢失）。

仓内现状：索引侧已制度化——`src/infra/pg.py` `verify_integrity()` 做 amcheck
全索引校验并**失败自动 REINDEX**（`run/check_pg.cmd` 入口）；表侧靠全表扫描 +
data_checksums。查损坏对象时 `pg_class` 过滤必须带 `relkind='r'`——
`WHERE relname LIKE 'xxx_v%'` 会把索引一起匹配进来，对索引 COUNT 会误判分区损坏。

（2026-07-25 判例细节——torn page 被 autovacuum 重写自愈、zero_damaged_pages
实际使用——仅旧会话自述，用户已不复记忆、仓内无日志残留，按未实证备用工具
对待，勿当实战经验引用。）

7-25 实战恢复两例（memory 一手亲历记载，project_card_raw_self_contained_archive.md）：
card_tag_v275、card_text_v271 坏分区经 card_snapshot 逐版本对比恢复；v319
set_id 从 backups dbf 修复——旧 rebuild 脚本漏读 CARD_SET_TIMING，关键发现
m_cardId 是整数 m_id 而非字符串。

另一独立判例 **2026-07-12**（locale_text 迁移期间，memory 记载）：蓝屏非正常
关机致 card_tag 第 1428 号数据页 torn page——页校验失败（checksum 不匹配）、
WAL redo 因 LSN 已是新值跳过该页，`data_checksums` 在读取时拦截、阻止脏数据
返回。完整 DROP 重建消除。与 7-25 案例互补：彼自愈、此拦截——checksums
拦截是设计内的工作面，非侥幸。

