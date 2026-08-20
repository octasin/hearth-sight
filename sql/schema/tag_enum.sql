-- mirror: 对账基准，勿直接执行

-- 语义见 docs/specs/schema/pg/tag_enum.md（为什么/读写方）

CREATE TABLE tag_enum (
    enum_class text NOT NULL,
    variant    text NOT NULL,
    value      integer NOT NULL,
    label      locale_text NOT NULL,
    PRIMARY KEY (enum_class, variant, value)
);
