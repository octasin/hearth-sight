-- card_race_names(dbf_id, version_id) → TEXT
-- 种族：主种族 tag 200 + card_race 表中的第二种族 tag。按 sort_order 排序，" · " 连接。

CREATE OR REPLACE FUNCTION card_race_names(p_dbf_id INT, p_version_id INT) RETURNS TEXT AS $$
DECLARE
    v_primary INT;
    race_ids  INT[] := '{}';
    parts     TEXT[] := '{}';
    label     TEXT;
    rec       RECORD;
BEGIN
    -- 主种族
    SELECT ct.value INTO v_primary
    FROM card_tag ct
    WHERE ct.version_id = p_version_id AND ct.dbf_id = p_dbf_id AND ct.tag_id = 200;

    IF v_primary > 0 THEN
        race_ids := array_append(race_ids, v_primary);
    END IF;

    -- 第二种族：遍历 card_race 表，检查 card_tag 中对应的 tag 值是否 > 0
    FOR rec IN SELECT cr.race_id, cr.tag_id FROM card_race cr
    LOOP
        IF EXISTS (
            SELECT 1 FROM card_tag ct
            WHERE ct.version_id = p_version_id AND ct.dbf_id = p_dbf_id
              AND ct.tag_id = rec.tag_id AND ct.value > 0
        ) THEN
            IF NOT rec.race_id = ANY(race_ids) THEN
                race_ids := array_append(race_ids, rec.race_id);
            END IF;
        END IF;
    END LOOP;

    IF array_length(race_ids, 1) IS NULL THEN
        RETURN NULL;
    END IF;

    -- 翻译 + 按 card_race.sort_order 排序（-1 排末尾）
    FOR rec IN
        SELECT (te.label ->> 'zhCN') AS lbl
        FROM unnest(race_ids) AS rid
        JOIN tag_enum te ON te.enum_class = 'TAG_RACE' AND te.variant = 's_raceNames' AND te.value = rid
        LEFT JOIN card_race cr ON cr.race_id = rid
        GROUP BY rid, cr.sort_order, te.label
        ORDER BY CASE WHEN MAX(cr.sort_order) >= 0 THEN 0 ELSE 1 END, MAX(cr.sort_order), rid
    LOOP
        parts := array_append(parts, rec.lbl);
    END LOOP;

    RETURN array_to_string(parts, ' · ');
END;
$$ LANGUAGE plpgsql STABLE;
