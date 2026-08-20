-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/keyword_text.md（为什么/读写方）

CREATE TABLE keyword_text (
    tag_id     integer NOT NULL,
    name       locale_text NOT NULL,
    text       locale_text NOT NULL,
    ref_text   locale_text NOT NULL,
    note       text NOT NULL DEFAULT ''::text,
    sort_order integer NOT NULL DEFAULT 0,
    PRIMARY KEY (tag_id)
);
