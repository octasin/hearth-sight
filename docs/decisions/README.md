# decisions/ — 决策与经验记录

记录本项目中**不可从代码和 specs 中直接读出**的东西：为什么这么做、放弃了哪些备选方案、
什么条件下可以重新考虑。代码能自解释的事实（路径、签名、用法）不写在这里。

## 目录结构

路径即元数据：`{lifecycle}/{class}/YYYY-MM-DD-主题.md`

### 生命周期（顶层文件夹）

- `implemented/` — 已落地的决策。文件描述**现状**（现在时），并在代码后续移动/改名/改默认值时
  **随同一个提交同步更新事实**（只更新事实，不改决策本身）。
- `rejected/` — 被否决的方案。只保留"防止重犯诱人错误"的价值；连这价值都没有就删掉。
- （归档：低复用价值的 implemented 记录移入 `archived/`，冻结，加 `Archived: YYYY-MM-DD` 行。）

> 不设 `proposed/`：提案性内容写进 `TODO.md` 或 lab 实验 NOTES，落地后在这里补 implemented 记录。

### 分类（嵌套文件夹，封闭集合）

| class | 覆盖范围 |
|---|---|
| `bug-fix` | 缺陷修复——尤其排查过程长、根因不明显的 bug。记录根因、为什么其他解释被排除。 |
| `architecture` | 关于 src 源码本身的结构决策：模块关系、数据流、schema/管线形态。 |
| `process` | 代码周边的工具与流程：管线编排方式、测试策略、环境与部署、仓库治理。 |
| `feature` | 新增用户/模型可见能力中，含非显然取舍的决策（纯实现细节不写）。 |

新增 class 需同时改本表和 `scripts/verify_decisions.py` 里的 `CLASSES`。

## 文件格式（由脚本强制）

开头三行固定：

```markdown
# Decision: <标题>

Status: implemented
```

（rejected 的 Status 为 `Status: rejected — <一行理由>`）

正文骨架，`## Alternatives considered` **必须存在**——没记录"击败了什么"的决策会邀请重复争论：

```markdown
## Problem
动机，脱离解决方案也能读懂。

## Decision
已落地的事实，现在时。

## Alternatives considered
每个真实的备选方案一段，加粗开头，写清它为什么输了。
（不可考的历史记录可写 `<!-- alternatives-not-recorded -->` 占位）

## Consequences
这个取舍付出了什么、买到了什么。
末尾按需标注：`不适用范围: <条件>` / `约束: <仅在此约束下成立>`。
```

bug-fix 类可把 `## Decision` 换成 `## Root cause` + `## Fix`，其余不变。

## 写入纪律

- 每个非平凡变更（改行为/契约/结构/流程）**在同一个提交里**新增或更新至少一条记录；
  更新已有记录即满足，不建重复条目。
- **事实就地改写，禁止追加变更历史**：路径/名称/默认值等事实随代码变更直接改写原句，
  "YYYY-MM-DD 更新：……"式的补丁段是反模式——它把决策变成被子，没人敢删旧层。
- 条目**不可变**：决策**反转**必须新开一条并交叉引用，不改写旧条目成反面。
- **取代合并**：旧条目被新条目**完全**取代且无独立复看价值时，可把其独有理由
  （Alternatives 中的独特项、Consequences 中的独特代价）并入新条目后删除，删除前修复全部入链；
  **部分**取代的保留两条互链。
- rejected 是稀有品：只有"仍在阻止一个可信的重犯"才值得单独成条，多数否决方案
  写进所属决策的 Alternatives 段即可。
- 蒸馏自 `docs/_import/` 收割材料的条目，文末标注 `来源: _import/<原文件名>`。

## 校验

```bash
python scripts/verify_decisions.py
```
