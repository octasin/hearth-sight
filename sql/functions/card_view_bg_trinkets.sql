-- card_view_bg_trinkets(p_version_id, p_dbf_ids) → TABLE
-- 酒馆战棋饰品表格视图。

CREATE OR REPLACE FUNCTION card_view_bg_trinkets(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名称"       TEXT,
    "种族池"     TEXT,
    "禁用种族"   TEXT,
    "类型"       TEXT,    -- tag 1635 法术派系 → 小型/大型
    "子类型"     TEXT,
    "刷出权重"   INT,     -- tag 3524
    "描述"       TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id               AS dbf_id,
        cr.m_noteminiguid     AS guid,
        (cr.m_name ->> 'zhCN')    AS name,

        -- 种族池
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

        -- 禁用种族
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

        -- 类型: tag 1635 → tag_enum 'TAG_SPELL_SCHOOL' 's_spellSchoolNames'
        CASE (te_type.label ->> 'zhCN')
            WHEN '小型' THEN '<span class="type-chip type-small">小型</span>'
            WHEN '大型' THEN '<span class="type-chip type-large">大型</span>'
            ELSE ''
        END,

        -- 子类型: 独立 chip，可重叠
        CONCAT(
            CASE WHEN COALESCE(t3443.value, 0) > 0 THEN '<span class="sub-chip sub-discount">折扣</span>' ELSE '' END,
            CASE WHEN COALESCE(t3551.value, 0) > 0 THEN '<span class="sub-chip sub-multi">多种族</span>' ELSE '' END,
            CASE WHEN COALESCE(t3519.value, 0) > 0 THEN '<span class="sub-chip sub-norace">无种族</span>' ELSE '' END
        ),

        t3524.value,
        (ct.plain_text ->> 'zhCN')

    FROM card_asset_data cr

    -- 类型（法术派系）
    LEFT JOIN card_tag t1635 ON t1635.version_id = p_version_id
        AND t1635.dbf_id = cr.m_id AND t1635.tag_id = 1635
    LEFT JOIN tag_enum te_type ON te_type.enum_class = 'TAG_SPELL_SCHOOL'
        AND te_type.variant = 's_spellSchoolNames'
        AND te_type.value = t1635.value

    -- 种族池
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

    -- 子类型
    LEFT JOIN card_tag t3443 ON t3443.version_id = p_version_id
        AND t3443.dbf_id = cr.m_id AND t3443.tag_id = 3443
    LEFT JOIN card_tag t3551 ON t3551.version_id = p_version_id
        AND t3551.dbf_id = cr.m_id AND t3551.tag_id = 3551
    LEFT JOIN card_tag t3519 ON t3519.version_id = p_version_id
        AND t3519.dbf_id = cr.m_id AND t3519.tag_id = 3519

    -- 刷出权重
    LEFT JOIN card_tag t3524 ON t3524.version_id = p_version_id
        AND t3524.dbf_id = cr.m_id AND t3524.tag_id = 3524

    -- 描述
    LEFT JOIN card_text ct ON ct.version_id = p_version_id
        AND ct.dbf_id = cr.m_id

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
