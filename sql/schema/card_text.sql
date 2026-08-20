-- mirror: 对账基准，勿直接执行

-- 分区父表：子表 *_vNNN 不入镜像

-- 语义见 docs/specs/schema/pg/card_text.md（为什么/读写方）

CREATE TABLE card_text (
    version_id        integer NOT NULL,
    dbf_id            integer NOT NULL,
    text_builder_type integer NOT NULL,
    raw_text          locale_text NOT NULL,
    html_text         locale_text NOT NULL,
    plain_text        locale_text NOT NULL,
    export_text       locale_text NOT NULL,
    PRIMARY KEY (version_id, dbf_id)
);
