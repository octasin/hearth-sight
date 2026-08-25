# docs/ — 记忆系统单树

本文件是整棵 docs 树的**权限矩阵**：什么内容写在哪、谁可写、何时写、谁校验。
写任何文档前先对表；判例参考根 AGENTS.md 与 `decisions/README.md`。

## 权限矩阵

| 子树 | 回答的问题 | 谁可写 | 写入时机 | 校验 |
|---|---|---|---|---|
| `specs/` | 系统现状是什么样的（what/how） | 人 + AI | 与对应代码**同一个提交**（改代码必同步 spec） | 覆盖率（`verify_repo`）；schema 镜像对账另跑 `verify_schema`（PG 依赖不进提交门禁） |
| `notes/` | 外部世界的结论（游戏数据格式、tag 语义）；经验与方法论沉淀（pg-pitfalls、collab-lessons） | 人 + AI | 结论被新证据**推翻时**更新同一文件；一事一文 | 卫生规则（禁脚本/时间戳混入） |
| `decisions/` | 为什么是这样、放弃了什么（why/why-not） | 人 + AI | 非平凡变更**同一个提交**新增/更新 | 骨架 + Alternatives 强制 |
| `game/` | 游戏数据只读快照（由 backups/<版本> 派生） | 仅人 | 游戏版本更新时手动重建 | 派生声明见 `game/README.md` |
| `tools/` | 外部项目代码参照 | 仅人 | 换用外部参照时手动 | 只读 |
| `_import/` | 收割冷冻区（外部记忆/待蒸馏材料的隔离区） | 人 + AI 拷入 | 收割时整批拷入 | **豁免一切校验**，只进不出，蒸馏完即删 |

## 术语

持久概念先入册 [glossary.md](glossary.md)（定义 + 易混辨析 + 出处），首次使用处链接词条；
禁止同义别名；改义 = 改词条 + 受影响文档同一提交。retired 词条保留防旧义复活。

## 界限（防串门）

- `specs/` = 我们系统的现状；`notes/` = 外部世界的结论；`decisions/` = 取舍与理由。
  三者回答的问题不同，不许互相收留对方的条目。
- 计划/提案不进 docs：未实施的写 `TODO.md` 或 lab 实验的 NOTES.md，spec 一律现在时。
- notes/ 的机制推断类结论（反编译/逆向/行为解释）按证据分级入账：L3 叙事未过反例检验
  不得进结论区（decisions/implemented/process/2026-08-21-evidence-grading-discipline.md）。
- 负面经验（"X 不行"）一律标注适用范围，落在 decisions 的 Consequences 末尾：
  `不适用范围: <有证据的条件>` 或 `约束: <仅在何种前提下成立>`——防止"上次没成功"被泛化成"永远不行"。
- 过时条目不改写成反面：新开一条并交叉引用（相对 markdown 链接）。

## 卫生规则（由 scripts/verify_repo.py 强制）

1. `docs/` 根下除本文件外不允许散落 md。
2. `notes/` 及其子目录：禁止 `_` 前缀文件、文件名含时间戳（如 `20260702T12`）、`.py`/`.sh` 等脚本——
   过程产物属于 `scripts/`（长期工具）或 lab（一次性），不属于结论区。
3. `decisions/` 骨架见其 README；`rejected/` 只保留仍能"防止重犯诱人错误"的条目。
4. 索引即目录树：不建 INDEX.md / README 大全，文件名可检索、可浏览。
5. 活文档引用可解析：AGENTS/glossary/todo README 等活表面及 specs 点名的仓内路径
   必须存在——spec 一律现在时，引用已删路径即陈旧；notes/decisions 豁免
   （历史陈述与外部世界路径合法）。docs↔code 过时嫌疑为报告非门禁（见
   `decisions/implemented/process/2026-08-20-docs-ref-integrity.md`）。

## 校验

```bash
python scripts/verify_repo.py
```

pre-commit 钩子（`.githooks/` + `core.hooksPath`）自动运行它——门禁靠机制，不靠记得。

## 约定接线（七点）

约定/机制变更落地时逐点过一遍——漏接即断链或漂移（判例：断链病灶族三起）：

1. **规则文本**：对应区域的家（todo/README.md、本文件、根 AGENTS.md）
2. **decision**：取舍与被否备选入档
3. **glossary**：新词汇定义先行
4. **权限矩阵**：本文件的谁写/何时写/谁校验有变即改
5. **门禁**：可机判项进 `verify_repo`；判不了的不硬上
6. **生成视图**：改卡片后重新生成 TODO.md
7. **知识路由**：论证借用的外部事实该进 notes 的进了没；park 话题证据先落家

## 治理动作可执行化

凡重复三次以上的治理动作（归档决策、收割蒸馏 `_import/` 条目、关闭 lab 实验），
成熟后做成 `scripts/` 脚本或 skill；本树的规则文本只说"做什么与何时做"，
不负责教"怎么做"——步骤属于脚本。

格式漂移时先改本文件或 decisions/README.md（规则），再改记录（内容）；顺序不可反。
