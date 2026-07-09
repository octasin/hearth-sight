# version 验收场景

所有 fatal 退出场景写入 `store/logs/assets/version.log`，弹出 Windows toast 通知，退出码 ≠ 0。正常完成仅写日志，不弹通知。

---

## 1. 获取版本信息

### Scenario: product.db 正常解析

- **Given** `infra/product_db/` 能正常定位并解析 product.db
- **And** protobuf 路径 f4.f1.f7 存在版本号字符串 `«36.0.0.245258»`
- **When** 调用 product_db 模块获取 `version_str`
- **Then** 返回 `«36.0.0.245258»`

### Scenario: product.db 不存在

- **Given** `C:/ProgramData/Battle.net/Agent/product.db` 文件不存在
- **When** 运行 version 管道
- **Then** fatal

### Scenario: product.db 中 f4.f1.f7 缺失

- **Given** product.db 存在但 protobuf 路径 f4.f1.f7 不存在或为空
- **When** 解析 version_str
- **Then** fatal

---

## 2. 计算 core_hash

### Scenario: core_hash 正常计算

- **Given** `dbf.unity3d` 和 `Strings/` 下全部文件可正常读取
- **When** 调用 `infra/core_hash/` 的 `compute()`
- **Then** 返回 32 位 hex 字符串

### Scenario: dbf.unity3d 缺失

- **Given** `dbf.unity3d` 文件不存在
- **When** 计算 core_hash
- **Then** fatal（core_hash 模块返回 error tuple）

### Scenario: Strings/ 目录为空

- **Given** `Strings/` 目录存在但无文件
- **When** 计算 core_hash
- **Then** fatal

---

## 3. 判重

### Scenario: 首次运行 — 无任何 version 行

- **Given** `version` 表为空
- **When** 查询 `(version_name, core_hash)`
- **Then** 无匹配行
- **And** 执行 INSERT 写入新行

### Scenario: 重复运行 — version_name 和 core_hash 都相同

- **Given** `version` 表中已有 `(version_name = «V1», core_hash = «H1»)`
- **And** 本轮提取的 `(version_name, core_hash)` 也是 `(«V1», «H1»)`
- **When** 判重查询
- **Then** 返回已有行的 `id`
- **And** 不执行 INSERT

### Scenario: Hotfix — version_name 相同但 core_hash 不同

- **Given** `version` 表中已有 `(version_name = «V1», core_hash = «H1»)`
- **And** 本轮 `version_name = «V1»` 但 `core_hash = «H2»`（暴雪暗改）
- **When** 判重查询
- **Then** `(«V1», «H1»)` 不匹配 `(«V1», «H2»)`
- **And** 执行 INSERT 写入新行，返回新 `id`

### Scenario: 大版本升级 — version_name 不同

- **Given** `version` 表中已有 `(version_name = «V1», core_hash = «H1»)`
- **And** 本轮 `version_name = «V2»`, `core_hash = «H2»`
- **When** 判重查询
- **Then** 无匹配行
- **And** 执行 INSERT 写入新行

---

## 4. 写入

### Scenario: 正常写入

- **Given** `version_name` 和 `core_hash` 已获取
- **And** 判重通过（需插入）
- **When** INSERT 执行
- **Then** `version` 表新增一行
- **And** 返回新行的 `id`
- **And** `extracted_at` 为当前时间戳

### Scenario: 已存在则跳过写入

- **Given** `(version_name, core_hash)` 已存在
- **When** 管道执行
- **Then** 不执行 INSERT
- **And** 返回已有 `id`
- **And** 日志记录 "已存在"

---

## 5. 表结构

### Scenario: UNIQUE 约束生效

- **Given** `version` 表中已有 `(version_name = «V1», core_hash = «H1»)`
- **When** 尝试直接 INSERT 相同的 `(«V1», «H1»)`
- **Then** PG 报 UNIQUE 冲突
- **And** 管道应在 INSERT 前先判重，不会走到此路径

### Scenario: 同 version_name 不同 core_hash 可以共存

- **Given** `version` 表中已有 `(version_name = «V1», core_hash = «H1»)`
- **When** INSERT `(version_name = «V1», core_hash = «H2»)`
- **Then** 写入成功，产生两行不同 `id` 但相同 `version_name` 的记录

---

## 6. 异常

### Scenario: PG 连接失败

- **Given** PG 不可达
- **When** 尝试查询或写入
- **Then** fatal
