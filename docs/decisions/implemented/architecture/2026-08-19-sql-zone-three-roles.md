# Decision: sql/ 三分——镜像 DDL、唯一定义、部署源

Status: implemented

## Problem

PG 定义三处分裂三种角色：表 DDL 手抄在 specs markdown 里（对账要解析 md 代码块）；
config/pg_views/*.sql 运行时零引用、实为部署到 PG 的函数源码，放错在"三写者活数据区"；
真相在活库且管线即迁移引擎（动态 DDL：CREATE IF NOT EXISTS + 分区 + ALTER ADD COLUMN），
任何静态文件都不能当迁移脚本执行。locale_text 复合类型在代码里有 4 份拷贝无唯一定义。

## Decision

sql/ 顶层三分：`schema/` 镜像 DDL——永不执行，对账基准，契约"文件 ⊆ 库"+ dynamic-columns
豁免声明；`types/` 复合类型唯一定义；`functions/` 部署源——幂等可执行，apply 脚本显式部署
（dry-run 先行），不被管线运行时隐式触发。specs 表文档撤出内嵌 DDL 改为互链：spec 管语义，
sql 管精确形态。

## Alternatives considered

**DDL 留在 specs md 内嵌。** 对账脆弱（解析 markdown），文档与代码混态，16 张表已证会漂移。

**函数 SQL 也归 docs。** 可执行部署源是代码不是记忆；进 docs 树违反 docs 权限矩阵。

**当可执行迁移脚本建库。** 与动态 DDL 直接矛盾——管线才是迁移引擎，静态重建不可表达。

## Consequences

Q5 定案（pg_views 迁 sql/functions）；对账只查一处；函数 apply 脚本入 W3。
约束: 镜像契约依赖 dynamic-columns 标注诚实——漏标注的动态表会持续误报，属标注债。
