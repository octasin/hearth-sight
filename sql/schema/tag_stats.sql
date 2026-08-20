-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/tag_stats.md（为什么/读写方）

CREATE TABLE tag_stats (
    tag_id         integer NOT NULL,
    version_id     integer NOT NULL,
    card_count     integer NOT NULL,
    non_zero_count integer NOT NULL,
    eq1_count      integer NOT NULL,
    distinct_count integer NOT NULL,
    PRIMARY KEY (tag_id, version_id),
    FOREIGN KEY (version_id) REFERENCES version
);
