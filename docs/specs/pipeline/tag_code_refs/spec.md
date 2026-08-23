# tag_code_refs — tag 代码引用生成

从反编译 C# 源码中提取每个 tag 的 `GAME_TAG.XXX` 引用，过滤字符串/注释内的假引用，用干净括号建 scope 索引，生成按 tag ID 索引的代码片段文件。

> **前置依赖**：`infra/enum_extractor/`、`pipeline/full_cs/`

## 输入

| 输入 | 来源 | 说明 |
|------|------|------|
| GAME_TAG 枚举 | `infra/enum_extractor/` | `enum_extractor.extract("GAME_TAG")`，返回 `{tag_id: enum_name}`。反转为 `{enum_name: tag_id}` 用于枚举名→tag ID 转换 |
| 反编译 C# | `artifacts/full_cs/*.cs` | ilspycmd 产物 |

## 输出

`artifacts/tag_code_refs.toml` — 数据格式见 `specs/schema/artifact/tag_code_refs.md`。

---

## 幂等性

从游戏文件计算 `version_name`（`product_db`）+ `core_hash`（`core_hash.compute()`）。若 `tag_code_refs.toml` 已有且 metadata 的 `version` + `core_hash` 匹配 → 跳过全量重建。见 `src/infra/version_check.py`。

## 算法概述

两遍扫描：

1. **Pass 1** — 正向扫描文件，建三张字符偏移表：
   - `string_ranges`：所有字符串字面量的范围（`"..."`、`$"..."`、`@"..."`、`'c'`）
   - `comment_ranges`：所有注释的范围（`//`、`/* */`）
   - 两张表均按 `start` 升序

2. **Pass 2** — 用表过滤：
   - 过滤在字符串/注释内的 `{` `}` → 干净括号列表
   - 过滤在字符串/注释内的 `GAME_TAG.XXX` → 干净引用列表
   - 用干净括号正向建 scope 索引
   - 用 scope 索引为每个干净引用查找上下文

---

## Pass 1：字符串 & 注释扫描

状态机逐字符推进，遇到字符串或注释起始符进入对应状态，直到终止符退出。

### 检测规则

| 类型 | 起始 | 终止 | 备注 |
|------|------|------|------|
| `//` 单行注释 | `//` | 行尾 `\n` | |
| `/* */` 多行注释 | `/*` | `*/` | |
| `"..."` 普通字符串 | `"` | 下一个未转义的 `"` | `\"` 跳过 |
| `@"..."` 逐字字符串 | `@"` | 下一个未转义的 `"` | `""` 为转义双引号 |
| `$"..."` 插值字符串 | `$"` | `"`（depth=0 时） | **拆成多段**：仅标记字符串字面量部分，`{code}` 洞留给 Pass 2 的括号扫描。depth 追踪 `{`/`}` 嵌套 |
| `'c'` 字符字面量 | `'` | `'` | `\'` 跳过 |

### 插值字符串拆分

`$"text {expr} more"` 记录两段字符串范围：`text ` 和 ` more`。`{expr}` 内的 `{` `}` 和 GAME_TAG 引用不被过滤——它们是真实代码。

实现方式：扫描时维护 `depth`（code hole 嵌套层级）。`depth == 0` 时在字符串字面量中；`{` 使 depth+1 并结束当前字面量段；`}` 使 depth-1 并在 depth 归零时开始新字面量段。

### 产出

`string_ranges`: `[Range(start, end), ...]` — `start` 为字符起始偏移（0-based），`end` 为字符结束偏移（exclusive）。按 `start` 升序。

`comment_ranges`: 同上。

---

## Pass 2：过滤 & scope 索引

### 2a. 括号清洗

逐字符扫描文件，遇到 `{` 或 `}` 时用二分查找检查是否落在任一 `string_ranges` 或 `comment_ranges` 内。在范围内 → 跳过，不在 → 加入干净列表。

产出：`[(line_no, is_open), ...]` — 按出现顺序，`is_open=True` 为 `{`，`False` 为 `}`。

### 2b. GAME_TAG 引用清洗

正则 `GAME_TAG\.(\w+)` 扫描文件。每个匹配的起始字符位置同样检查是否在字符串/注释范围内。在 → 跳过，不在 → 加入干净引用列表。

产出：`[(enum_name, line_no), ...]`

### 2c. 建 scope 索引

用干净括号列表**正向**建 scope 树。读到 `{` → push（记录 depth_before / start_line / sig_start / parent），读到 `}` → pop（记录完整 scope）。不识别签名内容，不区分 namespace/class/method——全部统一为 scope。

**签名收集**：push 时，从 `{` 行向上回溯，收集非空非 `}` 行作为 `sig_start`（上限 10 行）。行尾用 `rstrip()`（不是 `rstrip('\n')`）以兼容 `\r\n` 文件。`}` 检测用 `stripped.strip().startswith("}")` 以兼容缩进大括号。

**表达体属性/方法**（行内含 `=>` 且不改变括号深度）：记录为单行 scope（`start_line == end_line`），不 push/pop。

产出：`[Scope(depth_before, start_line, end_line, sig_start, parent), ...]`

### 2d. 查找上下文 scope

对每个干净 GAME_TAG 引用，线性扫描所有 scope，找包含该行的候选（`sig_start <= line_no <= end_line`）。按 `depth_before` 降序（从内到外）选取。返回**两个 scope**：

- **snippet scope**（最深符合条件的）：用于代码截取
- **title scope**（最浅符合条件的）：用于标题显示，指向方法签名行

两个都跳过根 scope（>80% 文件）和控制流块（<4 行）。

若候选全部被跳过 → 取最外层非根 scope。若没有候选 → 取命中行 ±3 行（不跨空行）作为上下文。

### 2e. 确定片段范围

从 `sig_start` 到 `end_line` 确定行范围（无上限截断——2026-08-23 裁决对齐代码，原"上限 200 行"声明无实现）。**不存储代码内容**——只记录行号范围（`snippet_start` / `snippet_end`），消费者按需从 `artifacts/full_cs/<file>` 读取。

### 2f. 合并 & 写入 TOML

**合并**：同一 tag 同一文件内，相邻命中（间距 ≤ 2 行）合并为一条 section。合并时 `lines` 数组收集所有命中行，`snippet_start` / `snippet_end` 取并集。

**写入**：按 tag ID 升序输出。每个 section 记录 `file` + `lines`（命中行列表，单独命中为 `[N]`）+ `snippet_start` / `snippet_end` + `title`。不存代码。GAME_TAG.cs 枚举行（`NAME = id`）作为每个 tag 的第一条 section。原子写入：先 `.tmp`，`os.replace()`。

**title 格式**：`"file · methodName:line"` — 从 title scope 的 sig_start 行用正则 `(\w+)\s*\(` 提取方法名。未匹配到方法名时省略 `· methodName` 部分，仅保留 `file:line`。

---

## 触发时机

每次管线运行全量重建。在 `full_cs` 完成之后执行（`enum_extractor` 不需要管线前置，直接调用子进程即可）。不依赖 `tag_registry` 的输出——tag ID 映射直接来自 `enum_extractor.extract("GAME_TAG")`。

## API 消费

`GET /api/tags/{id}/code-refs` 直接读 `artifacts/tag_code_refs.toml`，按 tag ID 取 sections 返回。

## 日志与错误处理

| 级别 | 场景 |
|------|------|
| **fatal** | `enum_extractor.extract("GAME_TAG")` 失败 |
| **warn** | full_cs 目录不存在（跳过，写空 TOML） |
