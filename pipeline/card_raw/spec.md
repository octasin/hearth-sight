# card_raw — dbf 解析与原始存档

游戏版本更新后，从 `dbf.unity3d` 提取 CARD 记录，清洗后写入 `card_raw` 表作为原始存档。

`card_raw` 是纯档案表——只有 `(version_id, m_id, data JSONB)` 三列。所有查询和 JOIN 走 `card_asset_data`，`card_raw.data` 仅作为"原始记录"在需要时被精确 JOIN。

> **前置依赖**：
> - `infra/dbf/` — 从 dbf.unity3d 提取 CARD asset
> - `pipeline/version/` — version 行必须已存在

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `version_id` | PG `version` 表 | 由 `pipeline/version/` 管道写入 |
| CARD asset | `infra/dbf/` | `read_records("CARD")` |
| EventMap | `infra/dbf/` | `read_event_map()`，用于清洗 Event 字段 |

## 输出 — card_raw 表

表结构见 `specs/schema/pg/card_raw.md`。

每行一条 CARD 记录。`data` JSONB 存清洗后的完整数据——locale 字段展开为 `{locale: text}`，Event 字段转为事件名字符串，其余字段保持原值。`m_ID` 保留在 data 中（保证 data 自包含），同时也作为 PK 列。

## data 字段格式

```json
{
    "m_ID": 67633,
    "m_name": {"enUS": "Fireball", "deDE": "Feuerball", ..., "zhCN": "火球术"},
    "m_textInHand": {"enUS": "Deal $6 damage.", "zhCN": "造成$6点伤害。"},
    "m_cardTextBuilderType": 4,
    "m_craftingEvent": "always",
    ...
}
```

---

## 处理流程

### 1. PG 连接

连接 PG，确保 `locale_text` 复合类型存在（`CREATE TYPE IF NOT EXISTS`）。建 `card_raw` 表（`CREATE TABLE IF NOT EXISTS`）。无索引——此表不被查询，仅被 `card_asset_data` 管线通过 PK 精确读取。

### 2. 版本查找

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal。

### 3. 完整性验证

```sql
SELECT COUNT(*) FROM card_raw WHERE version_id = %s;
```

有数据 → 跳过，正常退出。

### 4. 加载 EventMap

`dbf.read_event_map()` → `dbf.is_error()` → fatal。

### 5. 解析 CARD

`dbf.read_records("CARD")` → `dbf.is_error()` → fatal。

遍历每条 CARD 记录，清洗：

- **locale 字段**（`{m_locValues: [...], m_locId: N}`）：按固定索引展开为 `{locale: text}`，丢弃 `m_locId`。数组长度 ≠ 14 → fatal。
- **Event 字段**（以 `Event` 结尾的 int 值）：查 EventMap 转为事件名字符串。查不到 → `"!UNKNOWN:{val}"`，log error。
- **其余字段**：保持原值。

### 6. 写入

```python
INSERT INTO card_raw (version_id, m_id, data) VALUES %s
```

`execute_values` 批量写入。`m_id` 取自清洗后 data 的 `m_ID` 字段。

---

## 日志与错误处理

日志写入 `logs/pipeline/card_raw.log`。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD asset 缺失 / EventMap 缺失 / 多语言数组长度 ≠ 14 |
| **error** | Event ID 不在 EventMap |

---

## 边界情况

- **重复运行**：card_raw 已有数据 → 跳过
- **管道恢复**：独立 idempotent。card_raw 写完后 card_asset_data 失败 → 重跑 card_asset_data 管道即可，card_raw 会跳过

## 与其他资产的关系

| 下游资产 | 使用方式 |
|----------|---------|
| `pipeline/card_asset_data/` | 读取 `card_raw.data` 展开为列；FK 引用 `card_raw(version_id, m_id)` |
| `pipeline/card_text/` | 渲染时读取 `card_raw.data` JSONB 完整 dict（renderer 需要全部 CARD 字段做 tag 解析和 builder 调用） |

> 其余下游（`card_tag`、`card_counterpart`、`card_related` 等）通过 `card_asset_data` 间接引用，不再直接依赖 `card_raw`。
