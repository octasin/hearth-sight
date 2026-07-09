# card_raw 验收场景

每个场景独立验证。所有 scenario 覆盖 card_raw spec 中定义的处理流程。version 和 product.db 的前置逻辑由 `assets/version/` 和 `infra/product_db/` 各自的 BDD 覆盖，不在此重复。

所有报错退出场景写入 `store/logs/assets/card_raw.log`，弹出 Windows toast 通知，退出码 ≠ 0。skip（重复运行）仅写日志，不弹通知。

---

## 1. 前置条件

### Scenario: version 表有数据

- **Given** `version` 表中有至少一行记录
- **When** 查询 `SELECT id FROM version ORDER BY id DESC LIMIT 1`
- **Then** 返回有效的 `version_id`

### Scenario: version 表无数据

- **Given** `version` 表为空
- **When** 运行 card_raw 管道
- **Then** fatal，提示 version 管道未运行

---

## 2. 完整性验证

### Scenario: 首次导入

- **Given** `version_id = «N»`
- **And** `card_raw` 表中不存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 判断为需要导入，继续解析

### Scenario: 重复运行 — 已有数据

- **Given** `version_id = «N»`
- **And** `card_raw` 表中已存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 跳过，日志记录 "已完成"
- **And** 不弹通知，退出码 0

### Scenario: 部分数据 — 重建

- **Given** `version_id = «N»` 在 `version` 表中存在
- **And** `card_raw` 表中不存在 `version_id = «N»` 的行（被人为删除或上次崩溃回滚）
- **When** 验证
- **Then** 正常导入

---

## 2.4 文件定位

### Scenario: dbf.unity3d 不存在

- **Given** `install_path` 已知
- **And** `<install_path>/Data/Win/dbf.unity3d` 不存在
- **When** 运行 card_raw 管道
- **Then** fatal

---

## 3. dbf 解析

### 3.1 CARD

#### Scenario: CARD asset 缺失

- **Given** dbf.unity3d 加载成功
- **And** `Assets/Game/DBF-Asset/CARD.asset` 不存在
- **When** 解析 CARD
- **Then** fatal

#### Scenario: 多语言字段展开

- **Given** CARD 记录包含 `m_name: {"m_locValues": [«14 个字符串»], "m_locId": «N»}`
- **When** 清洗
- **Then** `m_name` 变为 `{"enUS": "…", "deDE": "…", …, "zhTW": "…"}`
- **And** `m_locId` 被丢弃

#### Scenario: 多语言字段数组长度异常

- **Given** CARD 记录包含 `{m_locValues: [«≠14 个元素»], "m_locId": «N»}`
- **When** 清洗
- **Then** fatal（格式变更）

#### Scenario: Event 字段转换（查得到）

- **Given** CARD 记录包含 `"m_battlegroundsActiveEvent": 203`
- **And** EventMap 中有 `203: "always"`
- **When** 清洗
- **Then** 该字段变为 `"always"`（字符串）

#### Scenario: Event 字段转换（查不到）

- **Given** CARD 记录包含 `"m_someEvent": «EventMap 中不存在的值»`
- **When** 清洗
- **Then** 该字段变为 `"«值»"`（字符串形式）
- **And** log error

#### Scenario: 普通字段保持原值

- **Given** CARD 记录包含 `"m_suggestionWeight": 0`
- **When** 清洗
- **Then** 保持原始类型和值不变

### 3.2 CARD_SET_TIMING

#### Scenario: asset 缺失

- **Given** `Assets/Game/DBF-Asset/CARD_SET_TIMING.asset` 不存在
- **When** 解析
- **Then** log error
- **And** 所有卡 set_id = NULL

#### Scenario: always 记录 — 直接取

- **Given** cardId=«X» 有 1 条记录，event 转换为 `"always"`，cardSetId=«S»
- **When** 过滤
- **Then** set_id = «S»

#### Scenario: post_xxx 记录 — 保留

- **Given** cardId=«X» 有 1 条记录，event 为 `"post_set_rotation_2024"`，cardSetId=«S»
- **When** 过滤
- **Then** set_id = «S»

#### Scenario: pre_xxx 记录 — 丢弃不 log

- **Given** cardId=«X» 有 1 条记录，event 为 `"pre_set_rotation_2024"`
- **When** 过滤
- **Then** 丢弃
- **And** 不输出 log

#### Scenario: always 与 post 同时存在 — always 优先

- **Given** cardId=«X» 有 2 条记录：
  - `"always"`, cardSetId=2
  - `"post_xxx"`, cardSetId=«Y»
- **When** 去重
- **Then** set_id = 2

#### Scenario: 多条 post 不同 set_id — 取第一个并 warn

- **Given** cardId=«X» 有 2 条记录（无 always）：
  - `"post_a"`, cardSetId=5
  - `"post_b"`, cardSetId=8
- **When** 去重
- **Then** set_id = 5
- **And** log warn

#### Scenario: 多条 post 相同 set_id — 不 warn

- **Given** cardId=«X» 有 2 条记录（无 always）：
  - `"post_a"`, cardSetId=5
  - `"post_b"`, cardSetId=5
- **When** 去重
- **Then** set_id = 5
- **And** 不输出 warn

#### Scenario: 未知 event — 丢弃并 error

- **Given** cardId=«X» 有 1 条记录，event 为 `"some_future"`（非 always/post/pre）
- **When** 过滤
- **Then** 丢弃
- **And** log error

#### Scenario: event ID 在 EventMap 中不存在 — 丢弃并 error

- **Given** `m_eventTimingEvent = «EventMap 中不存在的 ID»`
- **When** EventMap 查不到
- **Then** 丢弃
- **And** log error

#### Scenario: 全部丢弃 — set_id NULL

- **Given** cardId=«X» 有记录但全部被丢弃（均为 pre / 未知 / EventMap 缺失）
- **When** 去重
- **Then** set_id = NULL
- **And** log error

#### Scenario: 无记录 — set_id NULL（正常）

- **Given** cardId=«X» 在 CARD_SET_TIMING 中完全没有记录
- **When** 去重
- **Then** set_id = NULL
- **And** 不 log

### 3.3 EventMap

#### Scenario: EventMap 缺失

- **Given** `Assets/Game/DBF-Asset/EventMap.asset` 不存在
- **When** 构建 EventMap
- **Then** fatal

#### Scenario: EventMap 构建

- **Given** EventMap.asset 中 `m_Keys = ["always", …]`、`m_Values = [203, …]`
- **When** 读取
- **Then** 得到 `{203: "always", …}` 映射

---

## 4. 数据整理与写入

### Scenario: guid 缺失

- **Given** 某 CARD 记录不包含 `m_noteMiniGuid` 字段
- **When** 整理
- **Then** guid = NULL（数据库 NULL，非空字符串）
- **And** `data` JSONB 中不存在 `m_noteMiniGuid`

### Scenario: 正常写入

- **Given** N 条 CARD 记录已解析
- **And** CARD_SET_TIMING 已过滤
- **When** 写入
- **Then** `card_raw` 表新增 N 行
- **And** 每行含 `dbf_id`、`version_id`、`set_id`、`guid`、`data`
- **And** `data` 为清洗后的 CARD dict（不含 guid、set_id）
- **And** `guid` 取自 `m_noteMiniGuid`（不存在时 NULL）
- **And** `set_id` 取自 CARD_SET_TIMING 结果（无归属时 NULL）

### Scenario: 写入失败 — 回滚

- **Given** 数据已整理
- **When** 写入过程中 PG 出错
- **Then** ROLLBACK，`card_raw` 表保持写入前状态

### Scenario: PG 连接失败

- **Given** PG 不可达
- **When** 尝试写入
- **Then** fatal

---

## 5. 孤儿记录

### Scenario: CARD_SET_TIMING 中 cardId 不在 CARD 中

- **Given** CARD_SET_TIMING 中 `m_cardId = «CARD 中不存在的 ID»`
- **When** 过滤
- **Then** 忽略该条
- **And** log error

---

## 6. 异常

### Scenario: UnityPy 解析失败

- **Given** dbf.unity3d 存在但损坏或格式不兼容
- **When** `UnityPy.load(dbf_path)`
- **Then** fatal（含 traceback）
