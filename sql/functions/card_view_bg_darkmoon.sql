-- card_view_bg_darkmoon(p_version_id, p_dbf_ids) → TABLE
-- 酒馆战棋暗月宝藏表格视图。

CREATE OR REPLACE FUNCTION card_view_bg_darkmoon(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名称"       TEXT,
    "宝藏等级"   INT,
    "星级"       INT,
    "攻击"       INT,
    "生命"       INT,
    "卡牌描述"   TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id,
        cr.m_noteminiguid,
        (cr.m_name ->> 'zhCN'),

        COALESCE(t1735.value, 0),
        COALESCE(t1440.value, 0),
        CASE WHEN COALESCE(t202.value, 0) = 4 THEN COALESCE(t47.value, 0) END,
        CASE WHEN COALESCE(t202.value, 0) = 4 THEN COALESCE(t45.value, 0) END,

        (ct.plain_text ->> 'zhCN')

    FROM card_asset_data cr

    LEFT JOIN card_tag t1735 ON t1735.version_id = p_version_id
        AND t1735.dbf_id = cr.m_id AND t1735.tag_id = 1735
    LEFT JOIN card_tag t1440 ON t1440.version_id = p_version_id
        AND t1440.dbf_id = cr.m_id AND t1440.tag_id = 1440
    LEFT JOIN card_tag t202 ON t202.version_id = p_version_id
        AND t202.dbf_id = cr.m_id AND t202.tag_id = 202
    LEFT JOIN card_tag t47 ON t47.version_id = p_version_id
        AND t47.dbf_id = cr.m_id AND t47.tag_id = 47
    LEFT JOIN card_tag t45 ON t45.version_id = p_version_id
        AND t45.dbf_id = cr.m_id AND t45.tag_id = 45
    LEFT JOIN card_text ct ON ct.version_id = p_version_id
        AND ct.dbf_id = cr.m_id

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
