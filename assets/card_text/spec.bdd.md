# card_text 验收场景

所有报错退出场景写入 `store/logs/assets/card_text.log`，弹出 Windows toast 通知，退出码 ≠ 0。skip（重复运行）仅写日志，不弹通知。

---

## 1. 前置条件

### Scenario: version 表有数据

- **Given** `version` 表中有至少一行记录
- **When** 查询 `SELECT id FROM version ORDER BY id DESC LIMIT 1`
- **Then** 返回有效的 `version_id`

### Scenario: version 表无数据

- **Given** `version` 表为空
- **When** 运行 card_text 管道
- **Then** fatal

### Scenario: card_raw 有同版本数据

- **Given** `card_raw` 表中存在 `version_id = «N»` 的行
- **When** `SELECT COUNT(*) FROM card_raw WHERE version_id = «N»`
- **Then** count > 0

### Scenario: card_raw 无同版本数据

- **Given** `card_raw` 表中不存在 `version_id = «N»` 的行
- **When** 运行 card_text 管道
- **Then** fatal

---

## 2. 完整性验证

### Scenario: 首次导入

- **Given** `version_id = «N»`
- **And** `card_text` 表中不存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 继续导入

### Scenario: 重复运行 — 已有数据

- **Given** `version_id = «N»`
- **And** `card_text` 表中已存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 跳过，退出码 0

### Scenario: 部分数据 — 重建

- **Given** `version_id = «N»` 在 `version` 表中存在
- **And** `card_text` 表中不存在 `version_id = «N»` 的行
- **When** 验证
- **Then** 正常导入

---

## 3. 渲染

### Scenario: 正常渲染

- **Given** `card_raw.data.CARD` 包含 `m_textInHand`（含各 locale 文本）和 `m_cardTextBuilderType`
- **When** 调用 `build_text(card_data, locale)` 对所有 locale
- **Then** `html_text` 为渲染后的富文本（含 `<b>` 等标签）
- **And** `plain_text` 为 `html_text` 移除 HTML 标签后的纯文本
- **And** `export_text` 为 `html_text` 经 brace escaping
- **And** `text_builder_type` 取自 `m_cardTextBuilderType`

### Scenario: build_text 抛异常 — 降级为原文

- **Given** `build_text()` 对某卡某 locale 抛出异常
- **When** 渲染
- **Then** `html_text` = `m_textInHand[locale]` 原文
- **And** `plain_text` = `strip_html_tags(原文)`
- **And** `export_text` = `brace_escape(原文)`
- **And** log error
- **And** 管道继续处理其余卡牌

### Scenario: 卡牌缺少 CARD 键

- **Given** `card_data` 中不存在 `CARD` 键
- **When** 渲染
- **Then** 该卡全部 14 locale 写入 `''`
- **And** `text_builder_type` = 0
- **And** log error

### Scenario: 卡牌缺少 m_textInHand

- **Given** `card_data.CARD` 中不存在 `m_textInHand`
- **When** 渲染
- **Then** 该卡全部 14 locale 写入 `''`
- **And** log error

### Scenario: 某 locale 文本为空

- **Given** `m_textInHand[«locale»]` 为空字符串
- **When** 渲染
- **Then** `html_text` = `''`
- **And** `plain_text` = `''`
- **And** `export_text` = `''`

### Scenario: 某 locale 不在 m_textInHand 中

- **Given** `m_textInHand` 中缺少 `«locale»`
- **When** 取 `m_textInHand.get(locale, "")`
- **Then** raw_text 为空字符串
- **And** 该 locale 三列写入 `''`
- **And** log error

---

## 4. 写入

### Scenario: 正常写入

- **Given** N 张卡牌的渲染已完成
- **When** 写入
- **Then** `card_text` 表新增 N × 14 行
- **And** 每行含 `dbf_id`、`version_id`、`text_builder_type`、`locale`、`html_text`、`plain_text`、`export_text`

### Scenario: 写入失败 — 回滚

- **Given** 渲染已完成
- **When** 写入过程中 PG 出错
- **Then** ROLLBACK，`card_text` 表保持写入前状态

### Scenario: PG 连接失败

- **Given** PG 不可达
- **When** 尝试连接
- **Then** fatal

---

## 5. 边界情况

### Scenario: build_text 基于 card_data 的完整上下文

- **Given** `card_data` 包含 `CARD` 及其所有字段（如关联卡牌引用、tag 值等）
- **When** `build_text(card_data, locale)` 被调用
- **Then** 传入的 `card_data` 为完整 `card_raw.data` dict（不是仅 `CARD` 子对象）

### Scenario: 全部卡牌渲染均降级

- **Given** `build_text()` 对所有卡牌所有 locale 全部抛异常
- **When** 渲染
- **Then** 所有行用原文填充
- **And** error 计数 = N × 14
- **And** exit code ≠ 0
