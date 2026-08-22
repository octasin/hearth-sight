-- card_view_bg_buddies(p_version_id, p_dbf_ids) → TABLE
-- 酒馆战棋伙伴卡表格视图。分类/种族池/禁用种族来自关联英雄。

CREATE OR REPLACE FUNCTION card_view_bg_buddies(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名字"       TEXT,
    "分类"       TEXT,     -- 来自英雄
    "随从类型"   TEXT,     -- tag 200
    "种族池"     TEXT,     -- 来自英雄
    "禁用种族"   TEXT,     -- 来自英雄
    "星级"       INT,
    "攻击"       INT,
    "生命"       INT,
    "金卡检查"   TEXT,
    "卡牌描述"   TEXT,
    "金卡描述"   TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id,
        cr.m_noteminiguid,
        (cr.m_name ->> 'zhCN'),

        -- 分类: 来自英雄的 3166/3167
        CASE
            WHEN COALESCE(h_duos_exclusive.value, 0) > 0 THEN '<span class="cat-chip cat-duos">duos</span>'
            WHEN COALESCE(h_duos_disabled.value, 0) > 0 THEN '<span class="cat-chip cat-solos">solos</span>'
            ELSE '<span class="cat-chip cat-all">all</span>'
        END,

        -- 随从类型: tag 200 → enum
        CASE WHEN (te_race.label ->> 'zhCN') IS NOT NULL AND (te_race.label ->> 'zhCN') != ''
            THEN '<span class="rc rc-' || (te_race.label ->> 'zhCN') || '">' || (te_race.label ->> 'zhCN') || '</span>'
            ELSE '' END,

        -- 种族池: 来自英雄
        COALESCE(NULLIF(CONCAT(
            CASE WHEN COALESCE(hb2347.value,0)>0 THEN '<span class="rc rc-亡灵">亡灵</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1688.value,0)>0 THEN '<span class="rc rc-元素">元素</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1595.value,0)>0 THEN '<span class="rc rc-机械">机械</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1593.value,0)>0 THEN '<span class="rc rc-恶魔">恶魔</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1592.value,0)>0 THEN '<span class="rc rc-鱼人">鱼人</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1845.value,0)>0 THEN '<span class="rc rc-野猪人">野猪人</span>' ELSE '' END,
            CASE WHEN COALESCE(hb2272.value,0)>0 THEN '<span class="rc rc-纳迦">纳迦</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1594.value,0)>0 THEN '<span class="rc rc-野兽">野兽</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1591.value,0)>0 THEN '<span class="rc rc-龙">龙</span>' ELSE '' END,
            CASE WHEN COALESCE(hb2630.value,0)>0 THEN '<span class="rc rc-图腾">图腾</span>' ELSE '' END,
            CASE WHEN COALESCE(hb1596.value,0)>0 THEN '<span class="rc rc-海盗">海盗</span>' ELSE '' END,
            CASE WHEN COALESCE(hb3436.value,0)>0 THEN '<span class="rc rc-融合怪">融合怪</span>' ELSE '' END
        ),''),'<span class="rc rc-中立">中立</span>'),

        -- 禁用种族: 来自英雄
        (SELECT string_agg('<span class="rc rc-'||(te.label ->> 'zhCN')||'">'||(te.label ->> 'zhCN')||'</span>',''
            ORDER BY COALESCE(crs.sort_order,999),te.value)
         FROM card_tag ctb JOIN tag_enum te ON te.enum_class='TAG_RACE' AND te.variant='s_raceNames' AND te.value=ctb.value
         LEFT JOIN card_race crs ON crs.race_id=te.value
         WHERE ctb.version_id=p_version_id AND ctb.dbf_id=cr_hero.m_id AND ctb.tag_id IN(2703,3131,3132,3133) AND ctb.value>0),

        COALESCE(t1440.value, 0),
        COALESCE(t47.value, 0),
        COALESCE(t45.value, 0),

        -- 金卡检查
        CASE
            WHEN t1429.value IS NULL OR t1429.value = 0 THEN ''
            WHEN t1471.value = cr.m_id THEN ''
            ELSE '🚫'
        END,

        (ct.plain_text ->> 'zhCN'),
        (ct_golden.plain_text ->> 'zhCN')

    FROM card_asset_data cr

    -- 关联英雄: 英雄的 tag 2130 (伙伴牌) 指向此伙伴（取第一个英雄）
    LEFT JOIN LATERAL (
        SELECT ct.dbf_id as hero_id FROM card_tag ct
        WHERE ct.version_id = p_version_id
        AND ct.tag_id = 2130 AND ct.value = cr.m_id
        LIMIT 1
    ) t_companion ON true
    LEFT JOIN card_asset_data cr_hero ON cr_hero.version_id = p_version_id
        AND cr_hero.m_id = t_companion.hero_id

    -- 英雄分类
    LEFT JOIN card_tag h_duos_exclusive ON h_duos_exclusive.version_id = p_version_id
        AND h_duos_exclusive.dbf_id = cr_hero.m_id AND h_duos_exclusive.tag_id = 3166
    LEFT JOIN card_tag h_duos_disabled ON h_duos_disabled.version_id = p_version_id
        AND h_duos_disabled.dbf_id = cr_hero.m_id AND h_duos_disabled.tag_id = 3167

    -- 英雄种族池
    LEFT JOIN card_tag hb1591 ON hb1591.version_id=p_version_id AND hb1591.dbf_id=cr_hero.m_id AND hb1591.tag_id=1591
    LEFT JOIN card_tag hb1592 ON hb1592.version_id=p_version_id AND hb1592.dbf_id=cr_hero.m_id AND hb1592.tag_id=1592
    LEFT JOIN card_tag hb1593 ON hb1593.version_id=p_version_id AND hb1593.dbf_id=cr_hero.m_id AND hb1593.tag_id=1593
    LEFT JOIN card_tag hb1594 ON hb1594.version_id=p_version_id AND hb1594.dbf_id=cr_hero.m_id AND hb1594.tag_id=1594
    LEFT JOIN card_tag hb1595 ON hb1595.version_id=p_version_id AND hb1595.dbf_id=cr_hero.m_id AND hb1595.tag_id=1595
    LEFT JOIN card_tag hb1596 ON hb1596.version_id=p_version_id AND hb1596.dbf_id=cr_hero.m_id AND hb1596.tag_id=1596
    LEFT JOIN card_tag hb1688 ON hb1688.version_id=p_version_id AND hb1688.dbf_id=cr_hero.m_id AND hb1688.tag_id=1688
    LEFT JOIN card_tag hb1845 ON hb1845.version_id=p_version_id AND hb1845.dbf_id=cr_hero.m_id AND hb1845.tag_id=1845
    LEFT JOIN card_tag hb2272 ON hb2272.version_id=p_version_id AND hb2272.dbf_id=cr_hero.m_id AND hb2272.tag_id=2272
    LEFT JOIN card_tag hb2347 ON hb2347.version_id=p_version_id AND hb2347.dbf_id=cr_hero.m_id AND hb2347.tag_id=2347
    LEFT JOIN card_tag hb2630 ON hb2630.version_id=p_version_id AND hb2630.dbf_id=cr_hero.m_id AND hb2630.tag_id=2630
    LEFT JOIN card_tag hb3436 ON hb3436.version_id=p_version_id AND hb3436.dbf_id=cr_hero.m_id AND hb3436.tag_id=3436

    -- 随从类型
    LEFT JOIN card_tag t200 ON t200.version_id=p_version_id AND t200.dbf_id=cr.m_id AND t200.tag_id=200
    LEFT JOIN tag_enum te_race ON te_race.enum_class='TAG_RACE' AND te_race.variant='s_raceNames' AND te_race.value=t200.value

    -- 星级/攻击/生命
    LEFT JOIN card_tag t1440 ON t1440.version_id=p_version_id AND t1440.dbf_id=cr.m_id AND t1440.tag_id=1440
    LEFT JOIN card_tag t47   ON t47.version_id=p_version_id   AND t47.dbf_id=cr.m_id   AND t47.tag_id=47
    LEFT JOIN card_tag t45   ON t45.version_id=p_version_id   AND t45.dbf_id=cr.m_id   AND t45.tag_id=45

    -- 金卡
    LEFT JOIN card_tag t1429 ON t1429.version_id=p_version_id AND t1429.dbf_id=cr.m_id AND t1429.tag_id=1429
    LEFT JOIN card_tag t1471 ON t1471.version_id=p_version_id AND t1471.dbf_id=t1429.value AND t1471.tag_id=1471

    -- 卡牌描述（普通）
    LEFT JOIN card_text ct ON ct.version_id=p_version_id AND ct.dbf_id=cr.m_id
    -- 金卡描述
    LEFT JOIN card_text ct_golden ON ct_golden.version_id=p_version_id
        AND ct_golden.dbf_id=t1429.value

    WHERE cr.version_id=p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id=ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
