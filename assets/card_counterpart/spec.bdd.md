# card_counterpart 验收场景

所有报错退出场景写入 `store/logs/assets/card_counterpart.log`，退出码 ≠ 0。skip（重复运行）仅写日志，退出码 0。

---

## 1. 前置条件

### Scenario: version 表有数据

- **Given** `version` 表中有至少一行记录
- **When** 查询 `SELECT id FROM version ORDER BY id DESC LIMIT 1`
- **Then** 返回有效的 `version_id`

### Scenario: version 表无数据

- **Given** `version` 表为空
- **When** 运行 card_counterpart 管道
- **Then** fatal

---

## 2. 完整性验证

### Scenario: 首次导入

- **Given** `version_id = «N»`
- **And** `card_counterpart` 表中不存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 继续导入

### Scenario: 重复运行 — 已有数据

- **Given** `version_id = «N»`
- **And** `card_counterpart` 表中已存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 跳过，日志记录 "已完成"
- **And** 退出码 0

---

## 3. card_raw 前置依赖

### Scenario: card_raw 有同版本数据

- **Given** `card_raw` 表中存在 `version_id = «N»` 的行
- **When** `SELECT dbf_id FROM card_raw WHERE version_id = «N»`
- **Then** 得到非空 `dbf_id` 集合

### Scenario: card_raw 无同版本数据

- **Given** `card_raw` 表中不存在 `version_id = «N»` 的行
- **When** 运行 card_counterpart 管道
- **Then** fatal

---

## 4. dbf 解析

### Scenario: COUNTERPART_CARDS asset 缺失

- **Given** dbf.unity3d 加载成功
- **And** `Assets/Game/DBF-Asset/COUNTERPART_CARDS.asset` 不存在
- **When** 解析 COUNTERPART_CARDS
- **Then** fatal

### Scenario: 正常提取

- **Given** COUNTERPART_CARDS record: `{m_primaryCardId: «A», m_deckEquivalentCardId: «B»}`
- **When** 清洗
- **Then** `src_dbf_id = «A»`、`tgt_dbf_id = «B»`

### Scenario: 等价类——多张卡互相指向

- **Given** COUNTERPART_CARDS records 包含一个 16 张卡互相指向的等价类（~240 条 directed record）
- **When** 清洗
- **Then** 全部 240 条原样入库
- **And** 不补缺失的边、不合并为等价类

### Scenario: 重复 record — 去重

- **Given** 两条 `m_primaryCardId` 和 `m_deckEquivalentCardId` 都相同的 COUNTERPART_CARDS record
- **When** 清洗
- **Then** 只产生一行

### Scenario: 孤儿记录

- **Given** COUNTERPART_CARDS record 的 `m_primaryCardId = «Y»`
- **And** card_raw 的 `dbf_id` 集合中不包含 `«Y»`
- **When** 清洗
- **Then** 忽略该条
- **And** log error

---

## 5. 写入

### Scenario: 正常写入

- **Given** N 条 COUNTERPART_CARDS record 已清洗
- **When** 写入
- **Then** `card_counterpart` 表新增 M 行（N - 孤儿数）

### Scenario: 写入失败 — 回滚

- **Given** 数据已整理
- **When** 写入过程中 PG 出错
- **Then** ROLLBACK，`card_counterpart` 表保持写入前状态

### Scenario: PG 连接失败

- **Given** PG 不可达
- **When** 尝试写入
- **Then** fatal

---

## 6. 异常

### Scenario: UnityPy 解析失败

- **Given** dbf.unity3d 存在但损坏或格式不兼容
- **When** `UnityPy.load(dbf_path)`
- **Then** fatal

### Scenario: dbf.unity3d 不存在

- **Given** `install_path` 已知
- **And** `<install_path>/Data/Win/dbf.unity3d` 不存在
- **When** 运行 card_counterpart 管道
- **Then** fatal
