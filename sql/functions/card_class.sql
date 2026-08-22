-- card_class(dbf_id, version_id) → TEXT
-- 职业：多职业走 bitfield(476)，单职业走 tag 199。多个类用 " · " 连接。

CREATE OR REPLACE FUNCTION card_class(p_dbf_id INT, p_version_id INT) RETURNS TEXT AS $$
DECLARE
    v_multi  INT;
    v_class  INT;
    parts    TEXT[] := '{}';
    label    TEXT;
    i        INT;
BEGIN
    SELECT
        MAX(CASE WHEN ct.tag_id = 476 THEN ct.value END),
        MAX(CASE WHEN ct.tag_id = 199 THEN ct.value END)
    INTO v_multi, v_class
    FROM card_tag ct
    WHERE ct.version_id = p_version_id AND ct.dbf_id = p_dbf_id
      AND ct.tag_id IN (199, 476);

    IF v_multi > 0 THEN
        FOR i IN 0..31 LOOP
            IF ((v_multi >> i) & 1) = 1 THEN
                SELECT (t.label ->> 'zhCN') INTO label
                FROM tag_enum t
                WHERE t.enum_class = 'TAG_CLASS'
                  AND t.variant    = 's_classNames'
                  AND t.value      = i;
                IF label IS NOT NULL THEN
                    parts := array_append(parts, label);
                END IF;
            END IF;
        END LOOP;
    ELSIF v_class > 0 THEN
        SELECT (t.label ->> 'zhCN') INTO label
        FROM tag_enum t
        WHERE t.enum_class = 'TAG_CLASS'
          AND t.variant    = 's_classNames'
          AND t.value      = v_class;
        IF label IS NOT NULL THEN
            parts := array_append(parts, label);
        END IF;
    END IF;

    IF array_length(parts, 1) IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN array_to_string(parts, ' · ');
END;
$$ LANGUAGE plpgsql STABLE;
