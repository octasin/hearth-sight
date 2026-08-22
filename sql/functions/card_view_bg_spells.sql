-- card_view_bg_spells(p_version_id, p_dbf_ids) → TABLE
-- 酒馆战棋法术的表格视图。

CREATE OR REPLACE FUNCTION card_view_bg_spells(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名字"       TEXT,
    "分类"       TEXT,
    "种族池"     TEXT,
    "禁用种族池" TEXT,
    "星级"       INT,
    "费用"       INT,
    "描述"       TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id               AS dbf_id,
        cr.m_noteminiguid     AS guid,
        (cr.m_name ->> 'zhCN')    AS name,

        -- 分类: 3166 双打专属 / 3167 双打禁用
        CASE
            WHEN COALESCE(t_duos_exclusive.value, 0) > 0 THEN '<span class="cat-chip cat-duos">duos</span>'
            WHEN COALESCE(t_duos_disabled.value, 0) > 0 THEN '<span class="cat-chip cat-solos">solos</span>'
            ELSE '<span class="cat-chip cat-all">all</span>'
        END,

        -- 种族池: 全空则为中立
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

        -- 禁用种族池: 4 个 enum_set tag
        (SELECT string_agg('<span class="rc rc-' || (te.label ->> 'zhCN') || '">' || (te.label ->> 'zhCN') || '</span>', ''
                           ORDER BY COALESCE(cr_sort.sort_order, 999), te.value)
         FROM card_tag ct_banned
         JOIN tag_enum te ON te.enum_class = 'TAG_RACE'
             AND te.variant = 's_raceNames'
             AND te.value = ct_banned.value
         LEFT JOIN card_race cr_sort ON cr_sort.race_id = te.value
         WHERE ct_banned.version_id = p_version_id
           AND ct_banned.dbf_id = cr.m_id
           AND ct_banned.tag_id IN (2703, 3131, 3132, 3133)
           AND ct_banned.value > 0),

        COALESCE(t_tech.value, 0),
        COALESCE(t_cost.value, 0),
        (ct.plain_text ->> 'zhCN')

    FROM card_asset_data cr

    -- 分类
    LEFT JOIN card_tag t_duos_exclusive ON t_duos_exclusive.version_id = p_version_id
        AND t_duos_exclusive.dbf_id = cr.m_id AND t_duos_exclusive.tag_id = 3166
    LEFT JOIN card_tag t_duos_disabled ON t_duos_disabled.version_id = p_version_id
        AND t_duos_disabled.dbf_id = cr.m_id AND t_duos_disabled.tag_id = 3167

    -- 种族池（12 个 boolean tag）
    LEFT JOIN card_tag t_bound_1591 ON t_bound_1591.version_id = p_version_id
        AND t_bound_1591.dbf_id = cr.m_id AND t_bound_1591.tag_id = 1591
    LEFT JOIN card_tag t_bound_1592 ON t_bound_1592.version_id = p_version_id
        AND t_bound_1592.dbf_id = cr.m_id AND t_bound_1592.tag_id = 1592
    LEFT JOIN card_tag t_bound_1593 ON t_bound_1593.version_id = p_version_id
        AND t_bound_1593.dbf_id = cr.m_id AND t_bound_1593.tag_id = 1593
    LEFT JOIN card_tag t_bound_1594 ON t_bound_1594.version_id = p_version_id
        AND t_bound_1594.dbf_id = cr.m_id AND t_bound_1594.tag_id = 1594
    LEFT JOIN card_tag t_bound_1595 ON t_bound_1595.version_id = p_version_id
        AND t_bound_1595.dbf_id = cr.m_id AND t_bound_1595.tag_id = 1595
    LEFT JOIN card_tag t_bound_1596 ON t_bound_1596.version_id = p_version_id
        AND t_bound_1596.dbf_id = cr.m_id AND t_bound_1596.tag_id = 1596
    LEFT JOIN card_tag t_bound_1688 ON t_bound_1688.version_id = p_version_id
        AND t_bound_1688.dbf_id = cr.m_id AND t_bound_1688.tag_id = 1688
    LEFT JOIN card_tag t_bound_1845 ON t_bound_1845.version_id = p_version_id
        AND t_bound_1845.dbf_id = cr.m_id AND t_bound_1845.tag_id = 1845
    LEFT JOIN card_tag t_bound_2272 ON t_bound_2272.version_id = p_version_id
        AND t_bound_2272.dbf_id = cr.m_id AND t_bound_2272.tag_id = 2272
    LEFT JOIN card_tag t_bound_2347 ON t_bound_2347.version_id = p_version_id
        AND t_bound_2347.dbf_id = cr.m_id AND t_bound_2347.tag_id = 2347
    LEFT JOIN card_tag t_bound_2630 ON t_bound_2630.version_id = p_version_id
        AND t_bound_2630.dbf_id = cr.m_id AND t_bound_2630.tag_id = 2630
    LEFT JOIN card_tag t_bound_3436 ON t_bound_3436.version_id = p_version_id
        AND t_bound_3436.dbf_id = cr.m_id AND t_bound_3436.tag_id = 3436

    -- 星级 / 费用
    LEFT JOIN card_tag t_tech ON t_tech.version_id = p_version_id
        AND t_tech.dbf_id = cr.m_id AND t_tech.tag_id = 1440
    LEFT JOIN card_tag t_cost ON t_cost.version_id = p_version_id
        AND t_cost.dbf_id = cr.m_id AND t_cost.tag_id = 48

    -- 描述
    LEFT JOIN card_text ct ON ct.version_id = p_version_id
        AND ct.dbf_id = cr.m_id

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
