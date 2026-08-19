# TODO

## 迁移（当前阶段）

按 `docs/_import/migration-plan-v1.md` 执行：

- [ ] P0 骨架（本提交）
- [ ] P1 密钥改造：pg_hba 本地 trust + check_pg.cmd 去密码 + pg_config 置空；
      安装 pre-commit 钩子（`git config core.hooksPath .githooks`）
- [ ] P2 迁移：subtree 吸收 src/tests/specs/tools-src → 轻量复制 → 重量移动 → 路径修正
- [ ] P3 验证：测试基线比对（6 条已知失败一致）+ 管线干跑 + web 冒烟
- [ ] P4 记忆回填：`docs/_import/` 收割蒸馏 + decisions 回填 + notes 更新
- [ ] P5 改造：W3 清单逐项（card_text 去 ccb、工具链正式化…）

## 开放问题

见迁移计划第 5 节 Q1–Q10。
