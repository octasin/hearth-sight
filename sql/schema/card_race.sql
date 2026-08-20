-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/card_race.md（为什么/读写方）

CREATE TABLE card_race (
    race_id    integer NOT NULL,
    tag_id     integer NOT NULL,
    sort_order integer NOT NULL DEFAULT '-1'::integer,
    PRIMARY KEY (race_id)
);
