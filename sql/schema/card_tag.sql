-- mirror: 对账基准，勿直接执行

-- 分区父表：子表 *_vNNN 不入镜像

-- 语义见 docs/specs/schema/pg/card_tag.md（为什么/读写方）

CREATE TABLE card_tag (
    version_id       integer NOT NULL,
    dbf_id           integer NOT NULL,
    tag_id           integer NOT NULL,
    origin_value     integer NOT NULL,
    is_power_keyword boolean NOT NULL DEFAULT false,
    is_reference     boolean NOT NULL DEFAULT false,
    value            integer NOT NULL,
    ref_value        integer,
    PRIMARY KEY (version_id, dbf_id, tag_id)
);
