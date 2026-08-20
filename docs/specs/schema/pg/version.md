# version — PG 表定义

> 精确 DDL 镜像：`sql/schema/version.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`version` 表存储每次管道运行时发现的游戏版本。由 `pipeline/version/` 写入，被所有下游表通过 FK 引用。

## DDL

```sql
CREATE TABLE version (
    id              SERIAL PRIMARY KEY,
    version_name    TEXT NOT NULL,
    core_hash       TEXT NOT NULL,
    extracted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (version_name, core_hash)
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `id` | `SERIAL` | PK | 自增 | 内部主键，仅 PG 内部使用，不暴露给 TOML 等外部消费者 |
| `version_name` | `TEXT` | NOT NULL | product.db → f4.f1.f7 | 完整版本号字符串，如 `36.0.0.245258` |
| `core_hash` | `TEXT` | NOT NULL | `md5(dbf.unity3d + Strings/*)` | 与 `version_name` 联合判重 |
| `extracted_at` | `TIMESTAMPTZ` | NOT NULL, DEFAULT NOW() | `NOW()` | 管道执行时间 |

## 消费者

| 模块 | 用途 |
|------|------|
| 所有 pipeline step | 通过 `version_id` FK 定位当前版本数据 |
| web 搜索 | `WHERE version_id = (SELECT MAX(id) FROM version)` 取最新版本 |
