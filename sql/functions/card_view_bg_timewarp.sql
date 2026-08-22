-- card_view_bg_timewarp(p_version_id, p_dbf_ids) → TABLE
-- 酒馆战棋时空扭曲表格视图。

CREATE OR REPLACE FUNCTION card_view_bg_timewarp(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名称"       TEXT,
    "类型"       TEXT,     -- 4466=小型 / 4467=大型
    "转型"       TEXT,     -- tag 4462 (转型), chip when true
    "属性值"     TEXT,     -- 随从: X星X费X攻X血 / 非随从: X星X费
    "费用"       INT,      -- tag 48 COST
    "卡牌类型"   TEXT,     -- tag 202 → tag_enum CARDTYPE
    "随从类型"   TEXT,     -- tag 200 → tag_enum CARDRACE
    "种族池"     TEXT,     -- composite
    "禁用种族"   TEXT,     -- composite
    "刷出权重"   INT,      -- tag 4479
    "描述"       TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id,
        cr.m_noteminiguid,
        (cr.m_name ->> 'zhCN'),

        -- 类型: 4466=小型 / 4467=大型
        CASE
            WHEN COALESCE(t4466.value, 0) > 0 AND COALESCE(t4467.value, 0) > 0 THEN
                '<span class="type-chip type-small">小型</span><span class="type-chip type-large">大型</span>'
            WHEN COALESCE(t4466.value, 0) > 0 THEN '<span class="type-chip type-small">小型</span>'
            WHEN COALESCE(t4467.value, 0) > 0 THEN '<span class="type-chip type-large">大型</span>'
            ELSE ''
        END,

        CASE WHEN COALESCE(t4462.value, 0) > 0 THEN '<span class="sub-chip sub-transform">转型</span>' ELSE '' END,

        -- 属性值: 随从→X星X费X攻X血, 非随从→X星X费
        CASE WHEN COALESCE(t45.value, 0) > 0 OR COALESCE(t47.value, 0) > 0
            THEN COALESCE(t1440.value, 0) || '星' || COALESCE(t48.value, 0) || '费'
                 || COALESCE(t47.value, 0) || '攻' || COALESCE(t45.value, 0) || '血'
            ELSE COALESCE(t1440.value, 0) || '星' || COALESCE(t48.value, 0) || '费'
        END,

        COALESCE(t48.value, 0),

        -- 卡牌类型: tag 202 → enum
        CASE WHEN t202.value IS NOT NULL
            THEN '<span class="ctype-chip ctype-t' || t202.value || '">' || COALESCE((te_ctype.label ->> 'zhCN'), '?') || '</span>'
            ELSE '' END,

        -- 随从类型: tag 200 → enum
        CASE WHEN (te_race.label ->> 'zhCN') IS NOT NULL AND (te_race.label ->> 'zhCN') != ''
            THEN '<span class="rc rc-' || (te_race.label ->> 'zhCN') || '">' || (te_race.label ->> 'zhCN') || '</span>'
            ELSE '' END,

        -- 种族池
        COALESCE(NULLIF(CONCAT(
            CASE WHEN COALESCE(tb2347.value,0)>0 THEN '<span class="rc rc-亡灵">亡灵</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1688.value,0)>0 THEN '<span class="rc rc-元素">元素</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1595.value,0)>0 THEN '<span class="rc rc-机械">机械</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1593.value,0)>0 THEN '<span class="rc rc-恶魔">恶魔</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1592.value,0)>0 THEN '<span class="rc rc-鱼人">鱼人</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1845.value,0)>0 THEN '<span class="rc rc-野猪人">野猪人</span>' ELSE '' END,
            CASE WHEN COALESCE(tb2272.value,0)>0 THEN '<span class="rc rc-纳迦">纳迦</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1594.value,0)>0 THEN '<span class="rc rc-野兽">野兽</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1591.value,0)>0 THEN '<span class="rc rc-龙">龙</span>' ELSE '' END,
            CASE WHEN COALESCE(tb2630.value,0)>0 THEN '<span class="rc rc-图腾">图腾</span>' ELSE '' END,
            CASE WHEN COALESCE(tb1596.value,0)>0 THEN '<span class="rc rc-海盗">海盗</span>' ELSE '' END,
            CASE WHEN COALESCE(tb3436.value,0)>0 THEN '<span class="rc rc-融合怪">融合怪</span>' ELSE '' END
        ),''),'<span class="rc rc-中立">中立</span>'),

        -- 禁用种族
        (SELECT string_agg('<span class="rc rc-'||(te.label ->> 'zhCN')||'">'||(te.label ->> 'zhCN')||'</span>',''
            ORDER BY COALESCE(crs.sort_order,999),te.value)
         FROM card_tag ctb JOIN tag_enum te ON te.enum_class='TAG_RACE' AND te.variant='s_raceNames' AND te.value=ctb.value
         LEFT JOIN card_race crs ON crs.race_id=te.value
         WHERE ctb.version_id=p_version_id AND ctb.dbf_id=cr.m_id AND ctb.tag_id IN(2703,3131,3132,3133) AND ctb.value>0),

        t4479.value,
        (ct.plain_text ->> 'zhCN')

    FROM card_asset_data cr

    -- 类型
    LEFT JOIN card_tag t4466 ON t4466.version_id=p_version_id AND t4466.dbf_id=cr.m_id AND t4466.tag_id=4466
    LEFT JOIN card_tag t4467 ON t4467.version_id=p_version_id AND t4467.dbf_id=cr.m_id AND t4467.tag_id=4467
    LEFT JOIN card_tag t4462 ON t4462.version_id=p_version_id AND t4462.dbf_id=cr.m_id AND t4462.tag_id=4462
    LEFT JOIN card_tag t1440 ON t1440.version_id=p_version_id AND t1440.dbf_id=cr.m_id AND t1440.tag_id=1440
    LEFT JOIN card_tag t48   ON t48.version_id=p_version_id   AND t48.dbf_id=cr.m_id   AND t48.tag_id=48
    LEFT JOIN card_tag t47   ON t47.version_id=p_version_id   AND t47.dbf_id=cr.m_id   AND t47.tag_id=47
    LEFT JOIN card_tag t45   ON t45.version_id=p_version_id   AND t45.dbf_id=cr.m_id   AND t45.tag_id=45

    -- 卡牌类型 / 随从类型
    LEFT JOIN card_tag t202 ON t202.version_id=p_version_id AND t202.dbf_id=cr.m_id AND t202.tag_id=202
    LEFT JOIN tag_enum te_ctype ON te_ctype.enum_class='TAG_CARDTYPE' AND te_ctype.variant='s_cardTypeNames' AND te_ctype.value=t202.value
    LEFT JOIN card_tag t200 ON t200.version_id=p_version_id AND t200.dbf_id=cr.m_id AND t200.tag_id=200
    LEFT JOIN tag_enum te_race  ON te_race.enum_class='TAG_RACE'    AND te_race.variant='s_raceNames'    AND te_race.value=t200.value

    -- 种族池
    LEFT JOIN card_tag tb1591 ON tb1591.version_id=p_version_id AND tb1591.dbf_id=cr.m_id AND tb1591.tag_id=1591
    LEFT JOIN card_tag tb1592 ON tb1592.version_id=p_version_id AND tb1592.dbf_id=cr.m_id AND tb1592.tag_id=1592
    LEFT JOIN card_tag tb1593 ON tb1593.version_id=p_version_id AND tb1593.dbf_id=cr.m_id AND tb1593.tag_id=1593
    LEFT JOIN card_tag tb1594 ON tb1594.version_id=p_version_id AND tb1594.dbf_id=cr.m_id AND tb1594.tag_id=1594
    LEFT JOIN card_tag tb1595 ON tb1595.version_id=p_version_id AND tb1595.dbf_id=cr.m_id AND tb1595.tag_id=1595
    LEFT JOIN card_tag tb1596 ON tb1596.version_id=p_version_id AND tb1596.dbf_id=cr.m_id AND tb1596.tag_id=1596
    LEFT JOIN card_tag tb1688 ON tb1688.version_id=p_version_id AND tb1688.dbf_id=cr.m_id AND tb1688.tag_id=1688
    LEFT JOIN card_tag tb1845 ON tb1845.version_id=p_version_id AND tb1845.dbf_id=cr.m_id AND tb1845.tag_id=1845
    LEFT JOIN card_tag tb2272 ON tb2272.version_id=p_version_id AND tb2272.dbf_id=cr.m_id AND tb2272.tag_id=2272
    LEFT JOIN card_tag tb2347 ON tb2347.version_id=p_version_id AND tb2347.dbf_id=cr.m_id AND tb2347.tag_id=2347
    LEFT JOIN card_tag tb2630 ON tb2630.version_id=p_version_id AND tb2630.dbf_id=cr.m_id AND tb2630.tag_id=2630
    LEFT JOIN card_tag tb3436 ON tb3436.version_id=p_version_id AND tb3436.dbf_id=cr.m_id AND tb3436.tag_id=3436

    -- 刷出权重
    LEFT JOIN card_tag t4479 ON t4479.version_id=p_version_id AND t4479.dbf_id=cr.m_id AND t4479.tag_id=4479

    LEFT JOIN card_text ct ON ct.version_id=p_version_id AND ct.dbf_id=cr.m_id

    WHERE cr.version_id=p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id=ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
