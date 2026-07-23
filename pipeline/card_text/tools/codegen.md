# card_text — 代码生成（codegen）

当 `decompile.md` 检测到 C# builder 文件有变动时，自动调用 ccb 修改 Python renderer，然后全量渲染验证、生成 HTML 报告供人工审查。

## 前置依赖

- `pipeline/full_cs/` — 全量 C# 反编译源码（ccb 的上下文来源）
- `pipeline/card_text/tools/decompile.md` — C# diff 检测（触发条件）
- `ccb`（或 `claude`）— CLI，在 PATH 中
- git — 用于 renderer/ 源码追溯

## 触发条件

codegen 只在 **cs_changed = True** 时触发。即 decompile 步骤检测到 C# builder 文件有变动。

当 `cs_changed = False`（无 C# 变动或首次运行）时，跳过 codegen 全部流程，走原有的 `_step_check_complete` → `_step_render` 路径。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| C# diff | `artifacts/card_text_cs/` git diff | ccb 据此判断哪些 builder 需要修改 |
| `artifacts/full_cs/` | `pipeline/full_cs/` 管道产出 | ccb 的附加上下文（`--add-dir`） |
| renderer/ git 仓库 | `src/pipeline/card_text/renderer/.git` | 追踪 renderer 源码历史 |
| 渲染前数据 | `_render_cards()` 返回的 rows | codegen 前用当前代码全量渲染 |
| 渲染后数据 | `_render_cards()` 返回的 rows（reload 后） | codegen 后用新代码全量渲染 |

## 输出

| 输出项 | 目标 | 说明 |
|--------|------|------|
| 修改后的 renderer/ | `src/pipeline/card_text/renderer/` | ccb 直接编辑源文件 |
| HTML 报告 | `artifacts/codegen_reports/codegen_YYYY-MM-DD_HH-MM-SS.html` | 自包含 HTML，可在浏览器直接打开 |
| renderer git commit | `renderer/.git` | codegen 前的源码基线提交 |
| card_text 数据 | PG `card_text` 表 | codegen 后新代码的渲染结果 |

每次 codegen 生成一份新报告，历史报告保留不删除。报告由机器直接生成（不用 ccb/AI 介入）。

---

## 处理流程

### 1. renderer git 仓库初始化（首次）

`src/pipeline/card_text/renderer/` 不在任何 git 仓库中时，在其目录内 `git init`。

检查 `user.name` / `user.email` 已配置（与 `cardtext_cs/` 的 git 检查逻辑相同，未配则 fatal）。

创建 `.gitignore`，忽略 `__pycache__/` 和 `*.pyc`。全量 add + commit 建立初始基线，消息 `"initial baseline"`。

> renderer/ 位于 `src/` 下。当前项目根目录无外层 git，因此不构成嵌套仓库。若未来项目启用 git 管理，在根 `.gitignore` 中加一行 `src/pipeline/card_text/renderer/.git/` 即可消除嵌套。

### 2. 冻结基线

```bash
cd src/pipeline/card_text/renderer/
git add -A
git commit -m "pre-codegen: <version_name> <timestamp>"
```

此 commit 冻结 codegen 前的源码状态。即使 codegen 改坏了，`git reset --hard HEAD` 即可回退。

### 3. 渲染（codegen 前）

调用 `_render_cards(conn, version_id, tracker)` 获取当前（旧）代码的全量渲染结果 `rows_before`。

每行结构：`(version_id, dbf_id, text_builder_type, raw_sql, html_sql, plain_sql, export_sql, html_by_loc, raw_by_loc)`。`html_by_loc` 和 `raw_by_loc` 是 `{locale: text}` dict，供 diff 对比使用。

### 4. 调用 ccb

```bash
ccb -p "<prompt>" \
  --add-dir artifacts/full_cs/ \
  --add-dir src/pipeline/card_text/renderer/ \
  --add-dir artifacts/card_text_cs/
```

**prompt 内容**：告知 ccb C# 代码已更新（`artifacts/card_text_cs/` 中有 uncommitted diff）、要求更新 `renderer/` 中的 Python 实现、指定 EntityDef（静态）路径为唯一正确路径、给出 C# → Python 的映射规则、明确各个 Python 文件的职责边界。

prompt 中注入 `_build_type_table()` 生成的 builder type 映射表（type_id | enum_name | C# class），来源于 `enum_extractor.extract("Assets.Card.CardTextBuilderType")` + `CardTextBuilderFactory.cs` 解析。提取失败则 fatal（ccb 不应在缺少映射表的情况下工作）。

**超时**：600 秒。ccb 不可用（不在 PATH）时 error，管道退出。

**上下文**：ccb 可读取 `PROMPT.md`（renderer 目录下的经验积累文件）作为过往教训。

### 5. 重载模块

ccb 修改完成后，`importlib.reload` 所有 renderer 子模块，使后续渲染使用新代码。

```python
importlib.reload(sys.modules["src.pipeline.card_text.renderer.common"])
importlib.reload(sys.modules["src.pipeline.card_text.renderer.game_strings"])
importlib.reload(sys.modules["src.pipeline.card_text.renderer.minion_type_ref"])
importlib.reload(sys.modules["src.pipeline.card_text.renderer.bonus_effects"])
importlib.reload(sys.modules["src.pipeline.card_text.renderer.builders"])
importlib.reload(sys.modules["src.pipeline.card_text.renderer"])
```

### 6. 渲染（codegen 后）

再次调用 `_render_cards(conn, version_id, tracker)` 获取新代码的全量渲染结果 `rows_after`。

### 7. 源码 diff

codegen 后的变更留在 working tree 中（不自动 commit——由人审查报告后手动 commit）。

```bash
cd src/pipeline/card_text/renderer/
git diff --stat HEAD
git diff HEAD
```

输出两项：
- `source_stat`：文件级变更摘要（`--stat`）
- `source_diff`：完整 unified diff（= ccb 做的全部改动）

### 8. 渲染 diff

对比 `rows_before` 与 `rows_after`，以 `(dbf_id, locale)` 为键，提取 `html_text` 不同的行。

每条 diff 记录包含：

```
(dbf_id, locale, text_builder_type, raw_text, before_html, after_html)
```

`raw_text` 来自 `rows_after`（前后渲染的 raw_text 相同，都从 card_asset_data 读取）。

### 9. 生成 HTML 报告

**报告结构** — Tab 切换布局：

```
┌─ 标题：Codegen Report — 版本名 — 时间戳
│
├─ 操作区（始终可见）
│   [回滚] git reset --hard HEAD    [提交] git add -A && git commit -m "..."
│
├─ 概览条（始终可见）
│   源码变更：N 个文件  |  渲染变更：N 张卡，M 个 locale
│
├─ Tab 栏
│   [概览] [源码变更] [渲染变更]
│
├─ Tab 内容区（切换显示）
│
│   ▸ 概览 tab（默认激活）
│     版本信息 + 变更统计 + 受影响的 builder type 列表
│
│   ▸ 源码变更 tab
│     git diff --stat + 完整 unified diff（<pre>）
│
│   ▸ 渲染变更 tab
│     逐卡分组，每张卡：
│       标题：dbf_id + text_builder_type
│       表格：| Locale | Raw Text | Before | After |
```

**操作区**：
报告顶部始终显示两个命令，均在 `src/pipeline/card_text/renderer/` 目录下执行：
- **回滚**：`git reset --hard HEAD` — 撤销 ccb 的全部改动，回到 codegen 前状态
- **提交**：`git add -A && git commit -m "codegen: <version_name>"` — 接受 ccb 的改动

两个命令以可复制的代码块展示（`<code>` 或 `<pre>`），不通过浏览器执行 shell——报告是纯静态 HTML，命令仅供人复制到终端。

**报告风格**：
- 自包含 HTML，所有 CSS + JS 内联，无外部依赖
- Tab 切换用少量内联 JS（`onclick` 切换 display）
- `<pre>` 展示 diff 和文本内容，保留空格与换行
- 裸 HTML 标签（如 `<b>`）在报告中展示时做 escape，避免被浏览器解析

### 10. 写入 PG

生成报告后，将 `rows_after` 写入 `card_text` 表（DELETE + INSERT 在同一事务）。报告生成失败不影响 PG 写入——报告是增值输出，不阻塞管道。

---

## 关键设计决策

### 为什么全量渲染而不是只渲染受影响的 builder type

codegen 改动 builder 时可能影响基类（`CardTextBuilder.cs`）或公共逻辑（`common.py`），仅渲染受影响的 type 会漏掉间接变更。全量渲染性能成本低（~4000 卡 × 14 locale ≈ 5.6 万行，内存 ~30MB），准确性收益高。

### 为什么报告是机器生成而不是 ccb 写

ccb 不了解卡牌业务语义（哪些渲染结果是"正确"的），不应由它来总结对错。机器生成报告是把所有变更摊开给人看，人做最终判断。

### 为什么 renderer 用 git 跟踪

每次 codegen 前 commit 冻结基线，codegen 后的变更留在 working tree。好处：
- **溯源**：每次 codegen 的源码变更可追溯（`git log` 查看历史）
- **可回退**：codegen 改坏了直接 `git reset --hard HEAD` 恢复
- **不给 ccb 隐式权限**：diff 在 working tree 中处于 uncommitted 状态，明确传达"这些改动尚未被接受"——人审查报告后手动 commit

### 为什么 codegen 后的变更不自动 commit

自动 commit AI 生成的代码意味着心智上"通过"了。保持 uncommitted，让人审查报告后手动 `git add -A && git commit`。如果报告显示改动有问题，直接 `git reset --hard HEAD` 回退，无需 revert。

---

## 边界情况

- **renderer/ 尚无 git 仓库（首次）**：`git init`，创建 `.gitignore`，初始 commit 建立基线
- **git 身份未配置**：fatal，与 `cardtext_cs/` 的检查逻辑一致
- **ccb 不可用**：在步骤 4 中 error，后续步骤无意义，管道退出
- **源码无变动（ccb 未修改任何文件）**：`git diff HEAD` 为空，报告仍然生成（展示渲染 diff，如有）
- **渲染无变动（card_text 未受 codegen 影响）**：渲染 diff 为空，报告仅含源码 diff。概览标注"No render changes"
- **源码和渲染均无变动**：报告标注"No changes detected — codegen may have failed silently"
- **大量渲染变动（如基类改动影响所有卡）**：报告包含所有变动，不截断。单次变动量异常大时在概览中标注

## 日志

写入 `logs/pipeline/card_text.log`（与 card_text 管道共用）。

| 级别 | 场景 |
|------|------|
| **fatal** | git 身份未配置 |
| **error** | ccb 不可用 / git diff 失败 / 报告生成异常 |
| **info** | 渲染 diff 变动数量 / 报告路径 |

报告生成失败不提升为 fatal——渲染结果仍写入 PG，管道正常结束。error 累计导致最终 exit code ≠ 0。

## 与 PROMPT.md 的关系

`PROMPT.md` 是 codegen 的**输入**——ccb 在修改 renderer 时读取其中的经验教训。它由**人工维护**：审查报告后，人将值得记录的模式手动追加到 PROMPT.md。

报告 ≠ PROMPT.md。报告是一次性的事件记录，PROMPT.md 是累积的知识库。
