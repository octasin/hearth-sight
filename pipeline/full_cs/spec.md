# full_cs — 全量反编译

每次版本更新后，用 ilspycmd 全量反编译 `Assembly-CSharp.dll` 到 `artifacts/full_cs/`。

产出是供其他工具和 AI 读取的 C# 参考数据。不存 PG、不做 diff、不用 git——每次删掉重建。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `install_path` | `infra/paths/` | 定位 `Assembly-CSharp.dll` |
| `Assembly-CSharp.dll` | `<install_path>/Hearthstone_Data/Managed/Assembly-CSharp.dll` | 游戏 C# 代码 |
| `ilspycmd` | 系统 PATH | .NET 反编译命令行工具 |
| `version` | `artifacts/full_cs/version` | 上次反编译的版本标识（`version_name: + core_hash:`） |

## 输出

`artifacts/full_cs/` — 全部 C# 源文件（~4000 个 .cs） + `version` 文件。每次运行删除旧目录 → 重新生成。不纳入 git 管理。

## 处理流程

### 0. 检查是否已反编译

读 `artifacts/full_cs/version`，对比当前游戏 `product_db.read_version_str()` + `core_hash.compute()`。完全匹配 → 跳过后续步骤，直接退出。

不匹配或文件不存在 → 进入步骤 1。

### 1. 定位 DLL

调用 `paths.game()`（`infra/paths/`）获取安装目录，`is_error` → fatal。检查 DLL 文件存在。

### 2. 删除旧数据 + 反编译

```bash
rm -rf artifacts/full_cs
ilspycmd <install_path>/Hearthstone_Data/Managed/Assembly-CSharp.dll \
    -p -o artifacts/full_cs/
```

ilspycmd 不可用 → fatal。

### 3. 校验

检查 `artifacts/full_cs/` 非空即可。反编译失败 → fatal。

### 4. 写入版本文件

写入 `artifacts/full_cs/version`：`version_name: <version_str>\ncore_hash: <core_hash>\n`，供下次运行时对比跳步。

## 消费者

| 模块 | 用途 |
|------|------|
| `pipeline/card_text/tools/decompile.md` | 从 full_cs 提取 builder 文件做 diff 检测 |
| `pipeline/card_text/tools/codegen.md` | （未来）读取 full_cs 全文，自动修改 card_text_renderer |
| `pipeline/set_registry/` | Step 6：GameStrings.cs → s_cardSetNames 解析 |

## 日志

写入 `logs/pipeline/full_cs.log`。fatal 级别弹出 toast 通知。

| 级别 | 场景 |
|------|------|
| **fatal** | DLL 不存在 / ilspycmd 不可用 |
