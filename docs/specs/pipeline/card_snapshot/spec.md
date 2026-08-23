# card_snapshot — 四表快照构建

管线每版本运行完成后，从 card_asset_data + card_set + card_tag + card_text 四表读取数据，构建 JSONB 快照写入 `card_snapshot` 表。

`card_snapshot` 是管线中最后写 PG 的步骤（排在 card_text 之后），确保所有前置表数据已完整写入后再做快照。

> **前置依赖**：
> - `pipeline/version/` — version 表必须有当前版本行
> - `pipeline/card_asset_data/` — card_asset_data 表必须有同版本数据
> - `pipeline/card_set/` — card_set 表必须有同版本数据
> - `pipeline/card_tag/` — card_tag 表必须有同版本数据
> - `pipeline/card_text/` — card_text 表必须有同版本数据

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `version_id` | PG `version` 表 | 取最新 |
| card_asset_data | PG | 读取同版本全部行 |
| card_set | PG | 读取同版本 `(m_id, set_id)` |
| card_tag | PG | 读取同版本 `(dbf_id, tag_id, value)` |
| card_text | PG | 读取同版本 `(dbf_id, text_builder_type, raw_text, html_text, plain_text, export_text)` |

## 输出 — card_snapshot 表

表结构见 `specs/schema/pg/card_snapshot.md`。

---

## 处理流程

### 1. PG 连接

连接 PG。注册 `locale_text` 复合类型：

```python
psycopg2.extras.register_composite("locale_text", conn, globally=True)
```

不注册会导致 `SELECT *` 返回字符串而非 namedtuple → JSONB 存成字符串 → 恢复时类型错误。

### 2. 版本查找

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 3. 完整性验证

```sql
SELECT COUNT(*) FROM card_snapshot WHERE version_id = %s;
```

有数据 → 跳过，正常退出（幂等）。

### 4. 确保分区存在

```sql
CREATE TABLE IF NOT EXISTS card_snapshot_v{version_id}
    PARTITION OF card_snapshot FOR VALUES IN ({version_id});
```

分区父表 `card_snapshot` 由管线 `step_connect` 负责创建（`CREATE TABLE IF NOT EXISTS ... PARTITION BY LIST (version_id)`），`step_ensure_partition` 负责创建子分区。

### 5. 读取 card_asset_data

```sql
SELECT * FROM card_asset_data WHERE version_id = %s ORDER BY m_id;
```

动态读取列名（`cur.description`）。零行 → fatal。

### 6. 读取 card_tag

```sql
SELECT * FROM card_tag WHERE version_id = %s ORDER BY dbf_id, tag_id;
```

按 dbf_id 分组为 `{dbf_id: {tag_id_str: value}}` dict。零行 → fatal。

### 7. 读取 card_text

```sql
SELECT * FROM card_text WHERE version_id = %s;
```

按 dbf_id 索引为 `{dbf_id: {text_builder_type, raw_text, html_text, plain_text, export_text}}` dict。locale_text 列转为 `{locale: text}` dict。零行 → fatal。

### 8. 读取 card_set

```sql
SELECT * FROM card_set WHERE version_id = %s;
```

构建 `{m_id: set_id}` dict。零行 → warn（全部 set_id=null 继续）——set 数据可降级可修复（上游 card_asset_data 幂等检查重跑自愈、backups 可后补），非硬前置。

### 9. 构建 JSONB

遍历 card_asset_data 的每行，组装 snapshot：

```python
card_dict = {}
for colname, val in zip(columns, row):
    if colname == "version_id": continue
    if hasattr(val, '_fields'):          # locale_text → dict
        card_dict[colname] = dict(zip(LOCALES, val))
    elif val is not None:
        card_dict[colname] = val

snap_data = {
    "card": card_dict,
    "tags": tags_by_card.get(m_id, {}),
    "text": text_by_card.get(m_id),
    "set_id": set_by_card.get(m_id),
}
```

### 10. 写入

```python
INSERT INTO card_snapshot (version_id, m_id, data) VALUES %s
ON CONFLICT DO NOTHING
```

`execute_values` 批量写入，同事务 commit。PK 冲突（重跑场景）→ 跳过已存在行。

---

## 日志与错误处理

日志写入 `logs/pipeline/card_snapshot.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / card_asset_data 无同版本数据 / card_tag 无同版本数据 / card_text 无同版本数据 / PG 连接失败 |
| **error** | 行构建异常（record skipped） |
| **warn** | card_set 零行（全部 set_id=null 继续） |

---

## 边界情况

- **首次运行（分区不存在）**：步骤 4 创建分区，然后写入
- **版本更新**：新 version_id → 步骤 4 创建新分区 → 写入
- **重复运行**：步骤 3 检测到已有数据 → 跳过
- **部分表有数据**：card_asset_data / card_tag / card_text 任一为零行 → fatal。**card_set 特例：零行 → warn + 全部 set_id=null 继续**（set_id 是可后补字段——v319 曾从 backups dbf 修复；上游 card_asset_data 幂等检查发现 card_set 空会自愈重导）
- **card_set 全 NULL set_id**：CARD_SET_TIMING 解析未覆盖（历史实发 v41/45/47），快照照常带 null 归档——断裂信号查询见 notes/game-assumptions.md
- **card_text 某卡无数据**：该卡的 `text` 键为 null（正常现象，极少数 builder type 无匹配渲染器）
- **card_set 含非法 m_id**：只快照 card_asset_data 中存在的合法 m_id 的 card_set 行，不存在的 m_id 忽略

## 与其他资产的关系

| 资产 | 关系 |
|------|------|
| `pipeline/card_asset_data/` | 数据依赖——读取 card_asset_data 表 |
| `pipeline/card_set/` | 数据依赖——读取 card_set 表 |
| `pipeline/card_tag/` | 数据依赖——读取 card_tag 表 |
| `pipeline/card_text/` | 数据依赖——读取 card_text 表 |
| `recover.py` | 消费 snapshot 数据，恢复四表 |
| `pipeline/card_image/` | 顺序锁——card_image 依赖 card_snapshot（确保 snapshot 在卡图前完成） |

## 管道恢复策略

独立 idempotent。完整性检查基于 `card_snapshot` 的行数。前置表重跑后，需要手动 `DELETE FROM card_snapshot WHERE version_id = %s` 再重跑本管道。
