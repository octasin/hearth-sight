# card_text — 反编译变更检测

每次版本更新后，从 `artifacts/full_cs/` 提取 card_text_renderer 相关的 C# builder 文件到 `artifacts/card_text_cs/`（git 仓库），对比有无变动。如有变动，中断提醒审查——Python renderer 可能需要适配。

> **前置依赖**：`pipeline/full_cs/` — 全量反编译必须已运行。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `artifacts/full_cs/` | `pipeline/full_cs/` 管道产出 | 全量 C# 源码 |
| git | 系统 PATH | 版本对比 |

## 输出

| 输出项 | 目标 | 说明 |
|--------|------|------|
| builder `.cs` 文件 | `artifacts/card_text_cs/`（git 仓库） | card_text_renderer 相关的 C# builder 文件快照 |
| `version` 文件 | `artifacts/card_text_cs/version` | 当前 `version_name` + `core_hash` |

## 处理流程

### 1. 清理工作区

```
cd artifacts/card_text_cs && git reset --hard HEAD && git clean -fd
```

### 2. 从 full_cs 提取 builder 文件

从 `artifacts/full_cs/CardTextBuilderFactory.cs` 用正则 `new (\w+)` 提取所有被实例化的 builder 类名。

将以下文件从 `artifacts/full_cs/` 复制到 `artifacts/card_text_cs/`：
- `CardTextBuilderFactory.cs` — 分发 switch
- `CardTextBuilder.cs` — 基类
- `{ClassName}.cs` — 提取的每个 builder 类

不复制 `TextUtils.cs`、`GameStrings.cs` 等共享工具——它们的变更可能来自无关改动，纳入会导致误报。

### 3. 写入 version 文件

```toml
version_name = "36.0.0.245258"
core_hash = "5a4d5605..."
```

### 4. Diff 对比

```
git add version
git diff HEAD -- . ':!version'
```

| 结果 | 行为 |
|------|------|
| 无 diff | 继续。log info |
| 有 diff | log error + 输出 diff，中断。需人工审查（或触发 codegen） |

**首次运行**：`artifacts/card_text_cs/` 不为 git 仓库时，`git init`，检查 `user.name`/`user.email` 已配置（未配则 fatal），`git add -A && git commit` 建立基线，跳过 diff。

### 5. 存档

- **首次运行**：`git add -A && git commit -m "<version_name>"` 建立基线
- **无 diff**：无需操作
- **有 diff**：中断。diff 仍在 working tree 中，由人工审查后手动 `git commit`

## 日志

写入 `logs/pipeline/card_text.log`（与 card_text 管道共用日志文件）。

| 级别 | 场景 |
|------|------|
| **fatal** | full_cs 目录不存在 / git 身份未配 |
| **error** | .cs 文件有 diff（不致命，最终 exit code ≠ 0） |

> 有 diff 不代表数据坏了——只是提醒 renderer 代码可能需要跟新。card_text 管道仍可以正常渲染（用当前 Python renderer 的逻辑）。
