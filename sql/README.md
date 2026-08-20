# sql/ — 数据库侧定义

按**角色**分两半；两者都不是管线运行时读取的文件，管线是迁移引擎，运行时自己管 DDL。

## schema/ — 镜像 DDL（永不执行）

每表一个 `.sql`，是 DDL 对账脚本（`scripts/verify_repo.py` 后续模块）的**比对基准**，
也是给人读的规范形态。

- 文件头必须声明 `-- mirror: 对账基准，勿直接执行`；
- 契约：文件中的列必须存在于活库（**文件 ⊆ 库**）；含动态 DDL 的表（如 card_asset_data）
  头注声明 `-- dynamic-columns`，库中多出的列视为合法漂移，其余表的额外列即报违规；
- 与 `docs/specs/schema/pg/<table>.md` 互链：spec 管语义（为什么/读写方），本处管精确形态。

## types/ — 复合类型唯一定义

如 `locale_text.sql`。src/ 代码里的多份拷贝（W3 可选去重项）以此为准。

## functions/ — 部署源（幂等可执行）

`CREATE OR REPLACE FUNCTION card_view_*.sql` 等：运行形态活在 PG 里，这里是维护源。
修改后通过 apply 脚本显式部署（先 dry-run diff 后 apply），**不被管线运行时隐式触发**。

（历史：config/pg_views/ 18 个 SQL 于 P2 迁入此处；表 DDL 镜像提取属 W3 ⑨。）

用法：

```bash
uv run python scripts/apply_sql_functions.py          # dry-run：事务内试执行+回滚，按规范形分类
uv run python scripts/apply_sql_functions.py --apply  # 部署非 current 的文件
```
