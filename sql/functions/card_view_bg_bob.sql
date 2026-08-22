-- card_view_bg_bob(p_version_id, p_dbf_ids) → TABLE
-- 酒保皮肤表格视图。

CREATE OR REPLACE FUNCTION card_view_bg_bob(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名称"       TEXT,
    "稀有度"     TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id,
        cr.m_noteminiguid,
        (cr.m_name ->> 'zhCN'),

        CASE WHEN (te_rarity.label ->> 'zhCN') IS NOT NULL AND (te_rarity.label ->> 'zhCN') != ''
            THEN '<span class="rarity-chip rarity-' || (te_rarity.label ->> 'zhCN') || '">' || (te_rarity.label ->> 'zhCN') || '</span>'
            ELSE '' END

    FROM card_asset_data cr

    LEFT JOIN card_tag t203 ON t203.version_id = p_version_id
        AND t203.dbf_id = cr.m_id AND t203.tag_id = 203
    LEFT JOIN tag_enum te_rarity ON te_rarity.enum_class = 'TAG_RARITY'
        AND te_rarity.variant = 's_rarityNames' AND te_rarity.value = t203.value

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
