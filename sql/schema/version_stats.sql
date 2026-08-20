-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/version_stats.md（为什么/读写方）

CREATE TABLE version_stats (
    version_id integer NOT NULL,
    card_count integer NOT NULL,
    PRIMARY KEY (version_id),
    FOREIGN KEY (version_id) REFERENCES version
);
