-- card_view_hero_skin(p_version_id, p_dbf_ids) → TABLE
-- 英雄皮肤表格视图。

CREATE OR REPLACE FUNCTION card_view_hero_skin(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名称"       TEXT,
    "神话"       TEXT,
    "稀有度"     TEXT,
    "职业"       TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id,
        cr.m_noteminiguid,
        (cr.m_name ->> 'zhCN'),

        CASE WHEN COALESCE(t3564.value, 0) > 0
            THEN '<span class="mythic-chip">神话</span>'
            ELSE '' END,

        CASE WHEN (te_rarity.label ->> 'zhCN') IS NOT NULL AND (te_rarity.label ->> 'zhCN') != ''
            THEN '<span class="rarity-chip rarity-' || (te_rarity.label ->> 'zhCN') || '">' || (te_rarity.label ->> 'zhCN') || '</span>'
            ELSE '' END,
        CASE WHEN (te_class.label ->> 'zhCN') IS NOT NULL AND (te_class.label ->> 'zhCN') != ''
            THEN '<span class="class-chip class-' || (te_class.label ->> 'zhCN') || '">' || (te_class.label ->> 'zhCN') || '</span>'
            ELSE '' END

    FROM card_asset_data cr

    LEFT JOIN card_tag t3564 ON t3564.version_id = p_version_id
        AND t3564.dbf_id = cr.m_id AND t3564.tag_id = 3564
    LEFT JOIN card_tag t203 ON t203.version_id = p_version_id
        AND t203.dbf_id = cr.m_id AND t203.tag_id = 203
    LEFT JOIN card_tag t199 ON t199.version_id = p_version_id
        AND t199.dbf_id = cr.m_id AND t199.tag_id = 199

    LEFT JOIN tag_enum te_rarity ON te_rarity.enum_class = 'TAG_RARITY'
        AND te_rarity.variant = 's_rarityNames' AND te_rarity.value = t203.value
    LEFT JOIN tag_enum te_class ON te_class.enum_class = 'TAG_CLASS'
        AND te_class.variant = 's_classNames' AND te_class.value = t199.value

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
