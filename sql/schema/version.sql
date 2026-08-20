-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/version.md（为什么/读写方）

CREATE TABLE version (
    id           integer NOT NULL DEFAULT nextval('version_id_seq'::regclass),
    version_name text NOT NULL,
    core_hash    text NOT NULL,
    extracted_at timestamp with time zone NOT NULL DEFAULT now(),
    PRIMARY KEY (id)
);
