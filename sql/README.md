# sql/ — 数据库侧定义

按**角色**分两半；两者都不是管线运行时读取的文件，管线是迁移引擎，运行时自己管 DDL。

## schema/ — 镜像 DDL（永不执行）

每表一个 `.sql`，由 `scripts/verify_schema.py --sync` 从活库生成，是**对账基准**，也是
给人读的精确形态。

- 文件头声明 `-- mirror: 对账基准，勿直接执行`；
- 契约：**文件 ⊆ 库**——镜像列必须存在于活库；含动态 DDL 的表（如 card_asset_data）
  头注声明 `-- dynamic-columns`，库中多出的列视为合法漂移，其余表多列即违规；
  活库逻辑表无镜像同样违规；分区子表 `*_vNNN` 不参与；
- 对账比列存在性（及 `types/` 的属性集），不比类型细节——类型漂移靠再次 `--sync`
  的 git diff 显现；
- 与 `docs/specs/schema/pg/<table>.md` 互链：spec 管语义（为什么/读写方），本处管精确
  形态，冲突以镜像为准。

```bash
uv run python scripts/verify_schema.py          # 对账（schema 变更时手动跑；不进提交门禁——PG 依赖不阻断提交）
uv run python scripts/verify_schema.py --sync   # 从活库（再）生成镜像
```

**管线机械维持**：card_asset_data step（唯一改列结构的写者）运行前置对账——漂移即
fatal（缺表豁免兼容 bootstrap）；DDL 后自动 `--sync`，镜像 diff 随版本运行提交入库。

**手动 DDL 规矩**（镜像的方向与 functions 相反——库是源、往文件镜像）：

1. **方向**：镜像唯一写者是 `--sync`；手动 DDL 不手改镜像文件（改了也会被对账炸/下次
   sync 覆盖）。
2. **执行**：直接 psql 执行，不建迁移框架；DDL 原文不单独存档——结果进镜像、理由进
   decision。镜像不承诺从零重建库（PG 是外部状态，重建靠 backups/ + 管线）。
3. **同提交包**：手动 DDL 落库后，同一提交带齐 `--sync` 的镜像 diff + 语义 spec
   （新表建 `docs/specs/schema/pg/<表>.md`，改列更新对应 spec）+ decision。
4. **强制**：对账 tripwire 兜底——新表没同步炸"活库逻辑表无镜像"；固定表加列炸
   "库多出列未声明 dynamic-columns"（豁免需改 `DYNAMIC_COLUMNS_TABLES`，走 decision）。
   忘了规矩三的，下一次管线运行的前置对账会拦。
5. **删表**：`--sync` 只增改不删文件——已消失表的镜像由手动对账报告指出，删除随
   规矩三的提交处理。

## types/ — 复合类型唯一定义

如 `locale_text.sql`。src/ 代码里的多份拷贝（W3 可选去重项）以此为准。

## functions/ — 部署源（幂等可执行）

（card_view_* 表格函数已删——2026-08-25 死代码清理，Python table_views 全覆盖；
现存：card_class / card_race_names / card_stats / locale_get。）
修改后通过 apply 脚本显式部署（先 dry-run diff 后 apply），**不被管线运行时隐式触发**。

（历史：config/pg_views/ 18 个 SQL 于 P2 迁入此处；card_view_* 14 函数 2026-08-25 删除——
Python 迁移后成死代码，漂移风险由种族池改造实证；表 DDL 镜像 W3 ⑨ 已落 2026-08-20。）

用法：

```bash
uv run python scripts/apply_sql_functions.py          # dry-run：事务内试执行+回滚，按规范形分类
uv run python scripts/apply_sql_functions.py --apply  # 部署非 current 的文件
```
