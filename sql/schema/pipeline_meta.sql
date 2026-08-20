-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/pipeline_meta.md（为什么/读写方）

CREATE TABLE pipeline_meta (
    table_name   text NOT NULL,
    version_name text NOT NULL,
    core_hash    text NOT NULL,
    refreshed_at timestamp with time zone NOT NULL DEFAULT now(),
    PRIMARY KEY (table_name)
);
