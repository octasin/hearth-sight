-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/card_related.md（为什么/读写方）

CREATE TABLE card_related (
    src_dbf_id integer NOT NULL,
    tgt_dbf_id integer NOT NULL,
    PRIMARY KEY (src_dbf_id, tgt_dbf_id)
);
