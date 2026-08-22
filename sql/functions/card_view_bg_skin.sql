-- card_view_bg_skin(p_version_id, p_dbf_ids) → TABLE
-- 酒馆战棋皮肤表格视图。通过 tag 2039 关联父英雄，列与 bg_heroes 一致 + 稀有度。

CREATE OR REPLACE FUNCTION card_view_bg_skin(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id        INT,
    guid          TEXT,
    "名称"        TEXT,
    "分类"        TEXT,
    "种族池"      TEXT,
    "禁用种族"    TEXT,
    "护甲[>6k]"   INT,
    "护甲[<6k]"   INT,
    "护甲[duos]"  INT,
    "技能"        TEXT,
    "费用"        INT,
    "描述"        TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id               AS dbf_id,
        cr.m_noteminiguid     AS guid,
        (cr.m_name ->> 'zhCN')    AS name,

        -- 分类 (父英雄)
        CASE
            WHEN COALESCE(t_duos_exclusive.value, 0) > 0 THEN '<span class="cat-chip cat-duos">duos</span>'
            WHEN COALESCE(t_duos_disabled.value, 0) > 0 THEN '<span class="cat-chip cat-solos">solos</span>'
            ELSE '<span class="cat-chip cat-all">all</span>'
        END,

        -- 种族池 (父英雄)
        COALESCE(NULLIF(
            CONCAT(
                CASE WHEN COALESCE(t_bound_2347.value, 0) > 0 THEN '<span class="rc rc-亡灵">亡灵</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1688.value, 0) > 0 THEN '<span class="rc rc-元素">元素</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1595.value, 0) > 0 THEN '<span class="rc rc-机械">机械</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1593.value, 0) > 0 THEN '<span class="rc rc-恶魔">恶魔</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1592.value, 0) > 0 THEN '<span class="rc rc-鱼人">鱼人</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1845.value, 0) > 0 THEN '<span class="rc rc-野猪人">野猪人</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_2272.value, 0) > 0 THEN '<span class="rc rc-纳迦">纳迦</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1594.value, 0) > 0 THEN '<span class="rc rc-野兽">野兽</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1591.value, 0) > 0 THEN '<span class="rc rc-龙">龙</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_2630.value, 0) > 0 THEN '<span class="rc rc-图腾">图腾</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_1596.value, 0) > 0 THEN '<span class="rc rc-海盗">海盗</span>' ELSE '' END,
                CASE WHEN COALESCE(t_bound_3436.value, 0) > 0 THEN '<span class="rc rc-融合怪">融合怪</span>' ELSE '' END
            ), ''
        ), '<span class="rc rc-中立">中立</span>'),

        -- 禁用种族 (父英雄)
        (SELECT string_agg('<span class="rc rc-' || (te.label ->> 'zhCN') || '">' || (te.label ->> 'zhCN') || '</span>', ''
                           ORDER BY COALESCE(cr_sort.sort_order, 999), te.value)
         FROM card_tag ct_banned
         JOIN tag_enum te ON te.enum_class = 'TAG_RACE'
             AND te.variant = 's_raceNames'
             AND te.value = ct_banned.value
         LEFT JOIN card_race cr_sort ON cr_sort.race_id = te.value
         WHERE ct_banned.version_id = p_version_id
           AND ct_banned.dbf_id = cr_parent.m_id
           AND ct_banned.tag_id IN (2703, 3131, 3132, 3133)
           AND ct_banned.value > 0),

        -- 护甲值 (父英雄)
        COALESCE(t_armor.value, 0),
        COALESCE(t_low_armor.value, 0),
        COALESCE(t_duos_armor.value, 0),

        -- 技能 = 父英雄技能牌 → 名字
        (cr_hp.m_name ->> 'zhCN'),

        -- 费用 = 父英雄技能牌 → tag 48
        COALESCE(t_hp_cost.value, 0),

        -- 描述 = 父英雄技能牌 → plain_text + 升级后技能
        CONCAT(
            COALESCE((ct_hp.plain_text ->> 'zhCN'), ''),
            CASE
                WHEN t_hover.value IS NOT NULL AND t_hover.value > 0 THEN
                    CONCAT(
                        E'\n',
                        COALESCE((cr_hover.m_name ->> 'zhCN'), ''),
                        ' / ',
                        COALESCE(t_hover_cost.value, 0), '费',
                        ' / ',
                        COALESCE((ct_hover.plain_text ->> 'zhCN'), '')
                    )
                WHEN t_th_hp.value IS NOT NULL AND t_th_hp.value > 0 THEN
                    CONCAT(
                        E'\n',
                        COALESCE((cr_th_hp.m_name ->> 'zhCN'), ''),
                        ' / ',
                        COALESCE(t_th_hp_cost.value, 0), '费',
                        ' / ',
                        COALESCE((ct_th_hp.plain_text ->> 'zhCN'), '')
                    )
                ELSE ''
            END
        )

    FROM card_asset_data cr

    -- 父英雄: tag 2039 → 英雄卡 dbf_id
    LEFT JOIN card_tag t2039 ON t2039.version_id = p_version_id
        AND t2039.dbf_id = cr.m_id AND t2039.tag_id = 2039
    LEFT JOIN card_asset_data cr_parent ON cr_parent.version_id = p_version_id
        AND cr_parent.m_id = t2039.value

    -- 分类 (父英雄)
    LEFT JOIN card_tag t_duos_exclusive ON t_duos_exclusive.version_id = p_version_id
        AND t_duos_exclusive.dbf_id = cr_parent.m_id AND t_duos_exclusive.tag_id = 3166
    LEFT JOIN card_tag t_duos_disabled ON t_duos_disabled.version_id = p_version_id
        AND t_duos_disabled.dbf_id = cr_parent.m_id AND t_duos_disabled.tag_id = 3167

    -- 种族池 (父英雄)
    LEFT JOIN card_tag t_bound_1591 ON t_bound_1591.version_id = p_version_id
        AND t_bound_1591.dbf_id = cr_parent.m_id AND t_bound_1591.tag_id = 1591
    LEFT JOIN card_tag t_bound_1592 ON t_bound_1592.version_id = p_version_id
        AND t_bound_1592.dbf_id = cr_parent.m_id AND t_bound_1592.tag_id = 1592
    LEFT JOIN card_tag t_bound_1593 ON t_bound_1593.version_id = p_version_id
        AND t_bound_1593.dbf_id = cr_parent.m_id AND t_bound_1593.tag_id = 1593
    LEFT JOIN card_tag t_bound_1594 ON t_bound_1594.version_id = p_version_id
        AND t_bound_1594.dbf_id = cr_parent.m_id AND t_bound_1594.tag_id = 1594
    LEFT JOIN card_tag t_bound_1595 ON t_bound_1595.version_id = p_version_id
        AND t_bound_1595.dbf_id = cr_parent.m_id AND t_bound_1595.tag_id = 1595
    LEFT JOIN card_tag t_bound_1596 ON t_bound_1596.version_id = p_version_id
        AND t_bound_1596.dbf_id = cr_parent.m_id AND t_bound_1596.tag_id = 1596
    LEFT JOIN card_tag t_bound_1688 ON t_bound_1688.version_id = p_version_id
        AND t_bound_1688.dbf_id = cr_parent.m_id AND t_bound_1688.tag_id = 1688
    LEFT JOIN card_tag t_bound_1845 ON t_bound_1845.version_id = p_version_id
        AND t_bound_1845.dbf_id = cr_parent.m_id AND t_bound_1845.tag_id = 1845
    LEFT JOIN card_tag t_bound_2272 ON t_bound_2272.version_id = p_version_id
        AND t_bound_2272.dbf_id = cr_parent.m_id AND t_bound_2272.tag_id = 2272
    LEFT JOIN card_tag t_bound_2347 ON t_bound_2347.version_id = p_version_id
        AND t_bound_2347.dbf_id = cr_parent.m_id AND t_bound_2347.tag_id = 2347
    LEFT JOIN card_tag t_bound_2630 ON t_bound_2630.version_id = p_version_id
        AND t_bound_2630.dbf_id = cr_parent.m_id AND t_bound_2630.tag_id = 2630
    LEFT JOIN card_tag t_bound_3436 ON t_bound_3436.version_id = p_version_id
        AND t_bound_3436.dbf_id = cr_parent.m_id AND t_bound_3436.tag_id = 3436

    -- 护甲 (父英雄)
    LEFT JOIN card_tag t_armor      ON t_armor.version_id      = p_version_id
        AND t_armor.dbf_id      = cr_parent.m_id AND t_armor.tag_id      = 292
    LEFT JOIN card_tag t_low_armor  ON t_low_armor.version_id  = p_version_id
        AND t_low_armor.dbf_id  = cr_parent.m_id AND t_low_armor.tag_id  = 2954
    LEFT JOIN card_tag t_duos_armor ON t_duos_armor.version_id = p_version_id
        AND t_duos_armor.dbf_id = cr_parent.m_id AND t_duos_armor.tag_id = 3206

    -- 英雄技能 (父英雄 → tag 380 → hero power card)
    LEFT JOIN card_tag t_hp ON t_hp.version_id = p_version_id
        AND t_hp.dbf_id = cr_parent.m_id AND t_hp.tag_id = 380
    LEFT JOIN card_asset_data cr_hp ON cr_hp.version_id = p_version_id
        AND cr_hp.m_id = t_hp.value
    LEFT JOIN card_tag t_hp_cost ON t_hp_cost.version_id = p_version_id
        AND t_hp_cost.dbf_id = t_hp.value AND t_hp_cost.tag_id = 48
    LEFT JOIN card_text ct_hp ON ct_hp.version_id = p_version_id
        AND ct_hp.dbf_id = t_hp.value

    -- 升级技能 (父英雄 → tag 1078)
    LEFT JOIN card_tag t_hover ON t_hover.version_id = p_version_id
        AND t_hover.dbf_id = cr_parent.m_id AND t_hover.tag_id = 1078
    LEFT JOIN card_asset_data cr_hover ON cr_hover.version_id = p_version_id
        AND cr_hover.m_id = t_hover.value
    LEFT JOIN card_tag t_hover_cost ON t_hover_cost.version_id = p_version_id
        AND t_hover_cost.dbf_id = t_hover.value AND t_hover_cost.tag_id = 48
    LEFT JOIN card_text ct_hover ON ct_hover.version_id = p_version_id
        AND ct_hover.dbf_id = t_hover.value

    -- 变形后英雄 (父英雄 → tag 2153 → hero power via tag 380)
    LEFT JOIN card_tag t_transformed ON t_transformed.version_id = p_version_id
        AND t_transformed.dbf_id = cr_parent.m_id AND t_transformed.tag_id = 2153
    LEFT JOIN card_tag t_th_hp ON t_th_hp.version_id = p_version_id
        AND t_th_hp.dbf_id = t_transformed.value AND t_th_hp.tag_id = 380
    LEFT JOIN card_asset_data cr_th_hp ON cr_th_hp.version_id = p_version_id
        AND cr_th_hp.m_id = t_th_hp.value
    LEFT JOIN card_tag t_th_hp_cost ON t_th_hp_cost.version_id = p_version_id
        AND t_th_hp_cost.dbf_id = t_th_hp.value AND t_th_hp_cost.tag_id = 48
    LEFT JOIN card_text ct_th_hp ON ct_th_hp.version_id = p_version_id
        AND ct_th_hp.dbf_id = t_th_hp.value

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
