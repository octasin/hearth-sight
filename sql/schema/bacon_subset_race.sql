-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/bacon_subset_race.md（为什么/读写方）

CREATE TABLE bacon_subset_race (
    subset_tag_id integer NOT NULL,
    race_id       integer NOT NULL,
    PRIMARY KEY (subset_tag_id)
);
