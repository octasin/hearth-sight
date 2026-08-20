-- mirror: 对账基准，勿直接执行

-- 分区父表：子表 *_vNNN 不入镜像

-- 语义见 docs/specs/schema/pg/card_set.md（为什么/读写方）

CREATE TABLE card_set (
    version_id integer NOT NULL,
    dbf_id     integer NOT NULL,
    set_id     integer,
    PRIMARY KEY (version_id, dbf_id)
);
