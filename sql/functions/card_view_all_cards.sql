-- card_view_all_cards(v_id) → TABLE
-- 所有卡牌的表格视图。所有 tag 值在主查询一次性 JOIN，文本列用 SQL 表达式就地计算。

CREATE OR REPLACE FUNCTION card_view_all_cards(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    name         TEXT,
    stats        TEXT,
    card_type    TEXT,
    rarity       TEXT,
    class        TEXT,
    race         TEXT,
    spell_school TEXT,
    card_set     TEXT,
    card_text    TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id               AS dbf_id,
        cr.m_noteminiguid     AS guid,
        (cr.m_name ->> 'zhCN')    AS name,

        -- stats: 按 stats.py 条件拼字符串
        -- 顺序: blood(♦️) → frost(🔵) → unholy(🟩) → tech_level → cost → atk → health → armor → bg_low → bg_duos
        CONCAT(
            CASE WHEN COALESCE(t_blood.value, 0) > 0
                THEN repeat('♦️', t_blood.value) END,
            CASE WHEN COALESCE(t_frost.value, 0) > 0
                THEN repeat('🔵', t_frost.value) END,
            CASE WHEN COALESCE(t_unholy.value, 0) > 0
                THEN repeat('🟩', t_unholy.value) END,
            CASE WHEN COALESCE(t_tech.value, 0) > 0
                THEN t_tech.value || '星' END,
            CASE WHEN NOT (COALESCE(t_card_type.value, 0) = 4
                           AND (COALESCE(t_tech.value, 0) > 0
                                OR COALESCE(cs.set_id, 0) = 1453))
                THEN COALESCE(t_cost.value, 0) || '费' END,
            CASE WHEN COALESCE(t_card_type.value, 0) IN (4, 7, 23)
                      OR COALESCE(t_atk.value, 0) > 0
                THEN t_atk.value || '攻' END,
            CASE WHEN COALESCE(t_card_type.value, 0) IN (3, 4, 7, 23, 39)
                      OR COALESCE(t_health.value, 0) > 0
                THEN t_health.value || '血' END,
            CASE WHEN COALESCE(t_card_type.value, 0) = 3
                      OR COALESCE(t_armor.value, 0) > 0
                THEN t_armor.value || '甲' END,
            CASE WHEN COALESCE(t_low_armor.value, 0) > 0
                THEN t_low_armor.value || '甲[<6k]' END,
            CASE WHEN COALESCE(t_duos_armor.value, 0) > 0
                THEN t_duos_armor.value || '甲[duos]' END
        ) AS stats,

        CASE WHEN (te_type.label ->> 'zhCN') IS NOT NULL AND (te_type.label ->> 'zhCN') != ''
            THEN '<span class="ct-chip ct-' || (te_type.label ->> 'zhCN') || '">' || (te_type.label ->> 'zhCN') || '</span>'
            ELSE '' END AS card_type,

        CASE WHEN (te_rarity.label ->> 'zhCN') IS NOT NULL AND (te_rarity.label ->> 'zhCN') != ''
            THEN '<span class="rarity-chip rarity-' || (te_rarity.label ->> 'zhCN') || '">' || (te_rarity.label ->> 'zhCN') || '</span>'
            ELSE '' END AS rarity,

        -- class: 多职业 t476 bitfield / 单职业 t199
        COALESCE(
            (SELECT string_agg(
                '<span class="class-chip class-' || (te.label ->> 'zhCN') || '">' || (te.label ->> 'zhCN') || '</span>',
                ' ' ORDER BY bit_pos)
             FROM generate_series(0, 31) AS bit_pos
             JOIN tag_enum te ON te.enum_class = 'TAG_CLASS'
                 AND te.variant = 's_classNames'
                 AND te.value = bit_pos + 1
             WHERE (COALESCE(t_multi_class.value, 0) >> bit_pos) & 1 = 1),
            CASE WHEN (te_class.label ->> 'zhCN') IS NOT NULL AND (te_class.label ->> 'zhCN') != ''
                THEN '<span class="class-chip class-' || (te_class.label ->> 'zhCN') || '">' || (te_class.label ->> 'zhCN') || '</span>'
                ELSE '' END
        ) AS class,

        -- race: 主种族 t200 + card_race 第二种族
        (SELECT string_agg('<span class="rc rc-' || lbl || '">' || lbl || '</span>', ' ' ORDER BY ord, srt, rid) FROM (
            SELECT (te_r.label ->> 'zhCN') AS lbl,
                   0 AS ord, COALESCE(cr.sort_order, 999) AS srt, te_r.value AS rid
            FROM tag_enum te_r
            LEFT JOIN card_race cr ON cr.race_id = te_r.value
            WHERE te_r.enum_class = 'TAG_RACE' AND te_r.variant = 's_raceNames'
              AND te_r.value = COALESCE(t_race.value, -1) AND t_race.value > 0
            UNION ALL
            SELECT (te_r2.label ->> 'zhCN') AS lbl,
                   0 AS ord, COALESCE(cr2.sort_order, 999) AS srt, te_r2.value AS rid
            FROM card_race cr_base
            JOIN card_tag ct_r2 ON ct_r2.version_id = p_version_id
                AND ct_r2.dbf_id = cr.m_id
                AND ct_r2.tag_id = cr_base.tag_id
                AND ct_r2.value > 0
            JOIN tag_enum te_r2 ON te_r2.enum_class = 'TAG_RACE'
                AND te_r2.variant = 's_raceNames'
                AND te_r2.value = cr_base.race_id
            LEFT JOIN card_race cr2 ON cr2.race_id = cr_base.race_id
        ) sub) AS race,

        CASE WHEN (te_spell.label ->> 'zhCN') IS NOT NULL AND (te_spell.label ->> 'zhCN') != ''
            THEN '<span class="ss-chip ss-' || (te_spell.label ->> 'zhCN') || '">' || (te_spell.label ->> 'zhCN') || '</span>'
            ELSE '' END AS spell_school,
        (te_set.label ->> 'zhCN')    AS card_set,
        (ct.plain_text ->> 'zhCN')   AS card_text

    FROM card_asset_data cr

    -- stats tags
    LEFT JOIN card_tag t_blood      ON t_blood.version_id      = p_version_id AND t_blood.dbf_id      = cr.m_id AND t_blood.tag_id      = 2196
    LEFT JOIN card_tag t_frost      ON t_frost.version_id      = p_version_id AND t_frost.dbf_id      = cr.m_id AND t_frost.tag_id      = 2197
    LEFT JOIN card_tag t_unholy     ON t_unholy.version_id     = p_version_id AND t_unholy.dbf_id     = cr.m_id AND t_unholy.tag_id     = 2198
    LEFT JOIN card_tag t_tech       ON t_tech.version_id       = p_version_id AND t_tech.dbf_id       = cr.m_id AND t_tech.tag_id       = 1440
    LEFT JOIN card_tag t_cost       ON t_cost.version_id       = p_version_id AND t_cost.dbf_id       = cr.m_id AND t_cost.tag_id       = 48
    LEFT JOIN card_tag t_atk        ON t_atk.version_id        = p_version_id AND t_atk.dbf_id        = cr.m_id AND t_atk.tag_id        = 47
    LEFT JOIN card_tag t_health     ON t_health.version_id     = p_version_id AND t_health.dbf_id     = cr.m_id AND t_health.tag_id     = 45
    LEFT JOIN card_tag t_armor      ON t_armor.version_id      = p_version_id AND t_armor.dbf_id      = cr.m_id AND t_armor.tag_id      = 292
    LEFT JOIN card_tag t_low_armor  ON t_low_armor.version_id  = p_version_id AND t_low_armor.dbf_id  = cr.m_id AND t_low_armor.tag_id  = 2954
    LEFT JOIN card_tag t_duos_armor ON t_duos_armor.version_id = p_version_id AND t_duos_armor.dbf_id = cr.m_id AND t_duos_armor.tag_id = 3206

    -- classification tags
    LEFT JOIN card_tag t_card_type   ON t_card_type.version_id   = p_version_id AND t_card_type.dbf_id   = cr.m_id AND t_card_type.tag_id   = 202
    LEFT JOIN card_tag t_rarity      ON t_rarity.version_id      = p_version_id AND t_rarity.dbf_id      = cr.m_id AND t_rarity.tag_id      = 203
    LEFT JOIN card_tag t_class       ON t_class.version_id       = p_version_id AND t_class.dbf_id       = cr.m_id AND t_class.tag_id       = 199
    LEFT JOIN card_tag t_multi_class ON t_multi_class.version_id = p_version_id AND t_multi_class.dbf_id = cr.m_id AND t_multi_class.tag_id = 476
    LEFT JOIN card_tag t_race        ON t_race.version_id        = p_version_id AND t_race.dbf_id        = cr.m_id AND t_race.tag_id        = 200
    LEFT JOIN card_tag t_spell       ON t_spell.version_id       = p_version_id AND t_spell.dbf_id       = cr.m_id AND t_spell.tag_id       = 1635

    -- enum translations
    LEFT JOIN tag_enum te_type   ON te_type.enum_class   = 'TAG_CARDTYPE'     AND te_type.variant   = 's_cardTypeNames'     AND te_type.value   = t_card_type.value
    LEFT JOIN tag_enum te_rarity ON te_rarity.enum_class = 'TAG_RARITY'       AND te_rarity.variant = 's_rarityNames'       AND te_rarity.value = t_rarity.value
    LEFT JOIN tag_enum te_class  ON te_class.enum_class  = 'TAG_CLASS'        AND te_class.variant  = 's_classNames'        AND te_class.value  = t_class.value
    LEFT JOIN tag_enum te_spell  ON te_spell.enum_class  = 'TAG_SPELL_SCHOOL' AND te_spell.variant  = 's_spellSchoolNames'  AND te_spell.value  = t_spell.value

    -- card_set
    LEFT JOIN card_set cs      ON cs.version_id = p_version_id AND cs.dbf_id = cr.m_id
    LEFT JOIN tag_enum te_set  ON te_set.enum_class = 'TAG_CARD_SET' AND te_set.variant = 's_cardSetNames' AND te_set.value = cs.set_id

    -- card_text
    LEFT JOIN card_text ct ON ct.version_id = p_version_id AND ct.dbf_id = cr.m_id

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
