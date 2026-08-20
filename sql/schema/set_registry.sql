-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/set_registry.md（为什么/读写方）

CREATE TABLE set_registry (
    set_id              integer NOT NULL,
    is_wild             boolean NOT NULL DEFAULT false,
    is_standard         boolean NOT NULL DEFAULT false,
    enum_name           text,
    release_order       integer,
    is_collectible      boolean,
    is_expansion        boolean,
    craftable_when_wild boolean,
    set_filter_event    text,
    standard_event      text,
    PRIMARY KEY (set_id)
);
