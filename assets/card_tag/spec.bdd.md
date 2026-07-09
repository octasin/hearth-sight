# card_tag 验收场景

所有报错退出场景写入 `store/logs/assets/card_tag.log`，弹出 Windows toast 通知，退出码 ≠ 0。skip（重复运行）仅写日志，不弹通知。

---

## 1. 前置条件

### Scenario: version 表有数据

- **Given** `version` 表中有至少一行记录
- **When** 查询 `SELECT id FROM version ORDER BY id DESC LIMIT 1`
- **Then** 返回有效的 `version_id`

### Scenario: version 表无数据

- **Given** `version` 表为空
- **When** 运行 card_tag 管道
- **Then** fatal

---

## 2. 完整性验证

### Scenario: 首次导入

- **Given** `version_id = «N»`
- **And** `card_tag` 表中不存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 继续导入

### Scenario: 重复运行 — 已有数据

- **Given** `version_id = «N»`
- **And** `card_tag` 表中已存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 跳过，日志记录 "已完成"
- **And** 退出码 0

### Scenario: 部分数据 — 重建

- **Given** `version_id = «N»` 在 `version` 表中存在
- **And** `card_tag` 表中不存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 正常导入

---

## 3. card_raw 前置依赖

### Scenario: card_raw 有同版本数据

- **Given** `card_raw` 表中存在 `version_id = «N»` 的行
- **When** `SELECT dbf_id FROM card_raw WHERE version_id = «N»`
- **Then** 得到非空 `dbf_id` 集合

### Scenario: card_raw 无同版本数据

- **Given** `card_raw` 表中不存在 `version_id = «N»` 的行
- **When** 运行 card_tag 管道
- **Then** fatal（card_raw 管道未运行）

---

## 4. dbf 解析

### Scenario: CARD_TAG asset 缺失

- **Given** dbf.unity3d 加载成功
- **And** `Assets/Game/DBF-Asset/CARD_TAG.asset` 不存在
- **When** 解析 CARD_TAG
- **Then** fatal

### Scenario: 正常 tag 提取

- **Given** CARD_TAG record: `{m_cardId: «X», m_tagId: «T», m_tagValue: «V», m_isReferenceTag: 0, m_isPowerKeywordTag: 1}`
- **When** 清洗
- **Then** `dbf_id = «X»`、`tag_id = «T»`、`tag_value = «V»`
- **And** `is_power_keyword = TRUE`
- **And** `is_reference = FALSE`

### Scenario: is_power_keyword 和 is_reference 不存在

- **Given** CARD_TAG record 不包含 `m_isPowerKeywordTag` 和 `m_isReferenceTag`
- **When** 清洗
- **Then** `is_power_keyword = FALSE`
- **And** `is_reference = FALSE`

### Scenario: 孤儿记录 — m_cardId 不在 card_raw 中

- **Given** CARD_TAG record 的 `m_cardId = «Y»`
- **And** card_raw 的 `dbf_id` 集合中不包含 `«Y»`
- **When** 清洗
- **Then** 忽略该条
- **And** log error

---

## 5. 写入

### Scenario: 正常写入

- **Given** N 条 CARD_TAG record 已清洗
- **When** 写入
- **Then** `card_tag` 表新增 M 行（N - 孤儿数）
- **And** 每行含 `dbf_id`、`version_id`、`tag_id`、`tag_value`、`is_power_keyword`、`is_reference`

### Scenario: 写入失败 — 回滚

- **Given** 数据已整理
- **When** 写入过程中 PG 出错
- **Then** ROLLBACK，`card_tag` 表保持写入前状态

### Scenario: PG 连接失败

- **Given** PG 不可达
- **When** 尝试写入
- **Then** fatal

---

## 6. 异常

### Scenario: UnityPy 解析失败

- **Given** dbf.unity3d 存在但损坏或格式不兼容
- **When** `UnityPy.load(dbf_path)`
- **Then** fatal（含 traceback）

### Scenario: dbf.unity3d 不存在

- **Given** `install_path` 已知
- **And** `<install_path>/Data/Win/dbf.unity3d` 不存在
- **When** 运行 card_tag 管道
- **Then** fatal
