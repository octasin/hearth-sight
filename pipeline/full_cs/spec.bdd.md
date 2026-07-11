# full_cs 验收场景

全量反编译 Assembly-CSharp.dll → artifacts/full_cs/。不存 PG、不做 diff、每次删掉重建。

---

## 1. 版本检测与跳过

### Scenario: 版本文件匹配 — 跳过

- **Given** `artifacts/full_cs/version` 存在，内容为 `version_name: «V»\ncore_hash: «H»\n`
- **And** `product_db.read_version_str()` 返回 `«V»`
- **And** `core_hash.compute()` 返回 `«H»`
- **When** 运行 `_check_unchanged`
- **Then** 返回 True

### Scenario: version 文件不存在 — 继续

- **Given** `artifacts/full_cs/version` 不存在
- **When** 运行 `_check_unchanged`
- **Then** 返回 False

### Scenario: version 文件存在但内容不匹配 — 继续

- **Given** `artifacts/full_cs/version` 存在，内容为 `version_name: «old»\ncore_hash: «old_hash»\n`
- **And** `product_db.read_version_str()` 返回 `«new»`
- **And** `core_hash.compute()` 返回 `«new_hash»`
- **When** 运行 `_check_unchanged`
- **Then** 返回 False

### Scenario: product_db 读 version_str 报错 — 继续

- **Given** `artifacts/full_cs/version` 存在
- **And** `product_db.read_version_str()` 返回 error
- **When** 运行 `_check_unchanged`
- **Then** 返回 False

### Scenario: core_hash 计算报错 — 继续

- **Given** `artifacts/full_cs/version` 存在
- **And** `product_db.read_version_str()` 返回 `«V»`
- **And** `core_hash.compute()` 返回 error
- **When** 运行 `_check_unchanged`
- **Then** 返回 False

---

## 2. DLL 定位

### Scenario: paths.game() 报错 — fatal

- **Given** `paths.game()` 返回 error
- **When** 运行 `_step_get_dll`
- **Then** fatal

### Scenario: DLL 不存在 — fatal

- **Given** `paths.game()` 返回 `«game_path»`
- **And** `<game_path>/Hearthstone_Data/Managed/Assembly-CSharp.dll` 不存在
- **When** 运行 `_step_get_dll`
- **Then** fatal

### Scenario: DLL 存在 — 返回路径

- **Given** `paths.game()` 返回 `«game_path»`
- **And** `<game_path>/Hearthstone_Data/Managed/Assembly-CSharp.dll` 存在
- **When** 运行 `_step_get_dll`
- **Then** 返回该 DLL 的 Path

---

## 3. 反编译

### Scenario: ilspycmd 不在 PATH — fatal

- **Given** DLL 路径已知
- **And** `shutil.which("ilspycmd")` 返回 None
- **When** 运行 `_step_decompile`
- **Then** fatal

### Scenario: 正常反编译

- **Given** DLL 路径已知
- **And** `shutil.which("ilspycmd")` 返回 `«ilspycmd_path»`
- **And** `artifacts/full_cs/` 已存在旧数据
- **When** 运行 `_step_decompile`
- **Then** 先删除 `artifacts/full_cs/`
- **And** 调用 `ilspycmd «dll» -p -o «output_dir»`
- **And** 返回 output_dir

### Scenario: ilspycmd 返回非零 — fatal

- **Given** DLL 路径已知
- **And** `shutil.which("ilspycmd")` 返回 `«ilspycmd_path»`
- **And** `subprocess.run` 返回 `returncode=1`
- **When** 运行 `_step_decompile`
- **Then** fatal

---

## 4. 校验输出

### Scenario: 有 .cs 文件 — 通过

- **Given** `artifacts/full_cs/` 中有 `«N»` 个 `.cs` 文件
- **When** 运行 `_step_verify`
- **Then** log info 含文件数量
- **And** tracker 未调用 fatal

### Scenario: 无 .cs 文件 — fatal

- **Given** `artifacts/full_cs/` 中没有 `.cs` 文件
- **When** 运行 `_step_verify`
- **Then** fatal

---

## 5. 写入 version 文件

### Scenario: 正常写入

- **Given** `product_db.read_version_str()` 返回 `«V»`
- **And** `core_hash.compute()` 返回 `«H»`
- **When** 运行 `_step_write_version`
- **Then** `artifacts/full_cs/version` 内容为 `version_name: «V»\ncore_hash: «H»\n`

### Scenario: version_str 报错 — log error 并返回

- **Given** `product_db.read_version_str()` 返回 error
- **When** 运行 `_step_write_version`
- **Then** tracker 记录一条 error
- **And** version 文件未写入

### Scenario: core_hash 报错 — log error 并返回

- **Given** `product_db.read_version_str()` 返回 `«V»`
- **And** `core_hash.compute()` 返回 error
- **When** 运行 `_step_write_version`
- **Then** tracker 记录一条 error
- **And** version 文件未写入
