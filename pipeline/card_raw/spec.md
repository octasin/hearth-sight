# card_raw — dbf 解析与导入

游戏版本更新后，从 `dbf.unity3d` 提取 CARD 记录和系列归属信息，导入 PostgreSQL。

> **前置依赖**：
> - `infra/dbf/` — 从 dbf.unity3d 提取 CARD、CARD_SET_TIMING、EventMap asset
> - `pipeline/version/` — version 行必须已存在，card_raw 从 `version` 表取 `version_id`

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `version_id` | PG `version` 表 | 由 `pipeline/version/` 管道写入 |
| dbf asset | `infra/dbf/` | `read_records("CARD")`、`read_records("CARD_SET_TIMING")`、`read_event_map()` |
| `install_path` | `infra/paths/` | dbf 模块内部使用，card_raw 不直接依赖 |

## 输出 — card_raw 表

表结构见 `specs/schema/pg/card_raw.md`。

`data` 保留为 JSONB 而非拆散到列：CARD asset 有 ~200 个字段且随版本增减，JSONB 不需要 schema migration。

高频查询的多语言字段（name、short_name、flavor_text、how_to_get）从 JSONB 抽出为 `locale_text` 复合列，与 `card_raw` 同行存储。同一条 CARD 记录产出一行 `card_raw`，无需独立的 `card_locale` 表。

## data 字段格式

`card_raw.data` 是清洗后的 CARD.asset typetree dict。仅 `guid` 和 `set_id` 被抽到独立列（方便索引和查询），其余字段保持原样留在 JSONB 中。`m_ID` 仍在 data 里——不做去重删除。

```json
{
    "m_ID": 67633,
    "m_name": {"enUS": "Fireball", "deDE": "Feuerball", ..., "zhCN": "火球术"},
    "m_textInHand": {"enUS": "Deal $6 damage.", "zhCN": "造成$6点伤害。"},
    "m_cardTextBuilderType": 4,
    ...
}
```

保留 `data` 为 JSONB 而非拆散到列的原因：CARD asset 有 ~200 个字段，且随版本可能增减，JSONB 不需要 schema migration。多语言字段已展开为 `{locale: text}` 对象，Event 字段已转为事件名。

---

## 处理流程

### 1. 获取 version_id

从 PG `version` 表取最新记录：

```sql
SELECT id FROM version ORDER BY id DESC LIMIT 1;
```

无 version 行 → fatal（version 管道未运行）。

### 2. 完整性验证

```sql
SELECT COUNT(*) FROM card_raw WHERE version_id = %s;
```

- 有数据 → 已完成，跳过。日志记录，正常退出
- 无数据 → 正常导入

> 人为强制重导：手动 DELETE card_raw 行后重跑。

### 3. 解析 dbf asset

> EventMap 必须在解析 CARD 和 CARD_SET_TIMING **之前**加载（见 3.0），因为两者都需要 EventMap 做事件 ID → 名称转换。

#### 3.0 EventMap

调用 `dbf.read_event_map()`，返回 `{event_id: event_name}`。`dbf.is_error(event_map)` → fatal。

#### 3.1 CARD

调用 `dbf.read_records("CARD")`，返回 `list[dict]`。`dbf.is_error(records)` → fatal。

**多语言字段**（结构为 `{"m_locValues": [...], "m_locId": N}` 的 dict）：
将 `m_locValues` 数组按固定索引展开为 `{locale: text}`，丢弃 `m_locId`：

| 索引 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|------|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| locale | enUS | deDE | esES | esMX | frFR | itIT | jaJP | koKR | plPL | ptBR | ruRU | thTH | zhCN | zhTW |

数组长度 ≠ 14 → fatal（格式变更，需更新映射表）。

**Event 字段**（字段名以 `Event` 结尾的整数值）：查 EventMap 转为事件名字符串。查不到 → 转为 `"!UNKNOWN:{val}"`，log error。EventMap 不存在 → fatal。

**其余字段**：保持原值。

#### 3.2 CARD_SET_TIMING

调用 `dbf.read_records("CARD_SET_TIMING")`。`dbf.is_error(records)` → log error，所有卡 set_id 为 NULL（非 fatal）。

每条 record 含 `m_cardId`、`m_cardSetId`、`m_eventTimingEvent`（整数 ID，需通过 EventMap 查找事件名）。

> CARD 必须在此步骤之前解析完毕，用于构建有效 `m_ID` 集合做孤儿检测。

按 `m_cardId` 分组，每组：

1. 查 EventMap 将 `m_eventTimingEvent`（整数）转为事件名（字符串）。若 EventMap 中查不到 → 丢弃，log error
2. `always` → 保留；`post_*` → 保留；`pre_*` → 丢弃（历史归属，不 log）
3. 其他已知类型但非白名单 → 丢弃，log error
4. 去重优先级：`always` 优先；次选第一个 `post_*`；有多条不同 set_id 的 `post_*` 时 log warn
5. 所有记录被丢弃 → set_id 为 NULL，log error
6. 无记录 → set_id 为 NULL（正常，不 log）

孤儿记录（`m_cardId` 不在 CARD.`m_ID` 集合中）→ 忽略，log error。

### 4. 数据整理

每条 CARD 产出 `card_raw` 行：`(version_id, dbf_id, set_id, guid, artist_name, name, short_name, flavor_text, how_to_get, data)`。4 个 `locale_text` 复合列从 CARD 的多语言字段抽取——为 14 种 locale 分别组装 `ROW(…)::locale_text` 值。`data` 是清洗后的 CARD dict，多语言字段仍保留（保证 data 自包含）。若 `m_noteMiniGuid` 不存在 → guid 为 NULL。若 `m_artistName` 不存在 → artist_name 为 NULL。

### 5. 写入 PG

```python
conn = get_pg_connection()
try:
    execute_values(cur,
        "INSERT INTO card_raw (version_id, dbf_id, set_id, guid, artist_name, "
        "name, short_name, flavor_text, how_to_get, data) VALUES %s",
        card_raw_rows)
    conn.commit()
except Exception:
    conn.rollback()
    raise
```

> `execute_values` 批量写入，比逐行 INSERT 快 10-50x。`locale_text` 值使用 `ROW(…)::locale_text` 语法构造。

## 日志与错误处理

日志写入 `logs/pipeline/card_raw.log`。fatal 级别错误弹出 Windows toast 通知。非错误（重复运行跳过）仅写日志，不弹通知。

| 级别 | 场景 |
|------|------|
| **fatal** | version 表无数据 / CARD asset 缺失 / EventMap 缺失 / 多语言数组长度 ≠ 14 |
| **error** | CARD_SET_TIMING 缺失 / Event ID 不在 EventMap / CARD_SET_TIMING 孤儿记录 / 所有 set 记录被丢弃 |

> PG 连接失败由 `infra/pg/` 统一处理，不在本 spec 重复定义。

所有 error 级别问题记录日志但不中止管道。fatal 立即退出（exit code ≠ 0 + toast 通知）。管道结束时若累计 error > 0，同样 exit code ≠ 0。

## 边界情况

- **新卡牌无 set**：set_id 为 NULL。无 CARD_SET_TIMING 记录是正常；有记录但全被丢弃则 log error
- **一卡多个 post_* set_id 不同**：取第一个，log warn
- **重复运行**：card_raw 已有数据 → 跳过

## 与其他资产的关系

| 下游资产 | 使用方式 |
|----------|---------|
| `pipeline/card_tag/` | 从 `card_raw.dbf_id` 获取有效卡牌 ID 做孤儿检测 |
| `pipeline/card_text/` | 读 `card_raw.data` 的 `m_textInHand` 做文本渲染 |
| `pipeline/card_image/` | 读 `card_raw.guid` 和 `card_raw.data` 做卡图渲染 |
| `pipeline/build/` | 读 `card_raw` 全表导出 `cards.latest.json` |
| `web/cards/` | 展示卡牌详情（名称、趣闻等直接取 locale_text 列，JOIN `card_tag`） |

## 管道恢复策略

每个资产管道独立 idempotent——各自检查自己的数据完整性，不依赖其他管道的状态。如果整个管道链在中间某步失败（如 card_raw 成功但 card_tag 失败），只重新运行失败的管道即可。不需要回滚已成功的管道——它们的完整性检查会跳过已完成的工作。
