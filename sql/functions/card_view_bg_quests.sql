-- card_view_bg_quests(p_version_id, p_dbf_ids) → TABLE
-- 酒馆战棋任务卡的表格视图。种族池按 card_race.sort_order 排序，ban 系数同理。

CREATE OR REPLACE FUNCTION card_view_bg_quests(p_version_id INT, p_dbf_ids INT[] DEFAULT NULL)
RETURNS TABLE(
    dbf_id       INT,
    guid         TEXT,
    "名称"       TEXT,
    "种族池"     TEXT,
    "禁用种族"   TEXT,
    "最小值"     INT,
    "最大值"     INT,
    "基础值"     INT,
    "系数"       TEXT,
    "ban亡灵"    TEXT,
    "ban元素"    TEXT,
    "ban机械"    TEXT,
    "ban恶魔"    TEXT,
    "ban鱼人"    TEXT,
    "ban野猪人"  TEXT,
    "ban纳迦"    TEXT,
    "ban野兽"    TEXT,
    "ban龙"      TEXT,
    "ban海盗"    TEXT,
    "描述"       TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        cr.m_id               AS dbf_id,
        cr.m_noteminiguid     AS guid,
        (cr.m_name ->> 'zhCN')    AS name,

        -- 种族池: 12 个 boolean tag，按 card_race.sort_order 排序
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

        -- 禁用种族: 4 个 enum_set tag，按 card_race.sort_order 排序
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

        t_min.value,                 -- 无 tag 留空
        t_max.value,                 -- 默认无穷（NULL），无 tag 时留空
        COALESCE(t_progress.value, 0),                          -- 基础值 = tag535
        CASE WHEN t_base.value IS NOT NULL THEN t_base.value || '%' ELSE '' END,  -- 系数 = tag2642, 无 tag 留空

        -- ban 系数，按 card_race.sort_order 排序。有值（含 0）显示 N%，NULL（无此 tag）留空
        CASE WHEN t_ban_2652.value IS NOT NULL THEN t_ban_2652.value || '%' ELSE '' END,  -- 亡灵 sort 0
        CASE WHEN t_ban_2649.value IS NOT NULL THEN t_ban_2649.value || '%' ELSE '' END,  -- 元素 sort 1
        CASE WHEN t_ban_2646.value IS NOT NULL THEN t_ban_2646.value || '%' ELSE '' END,  -- 机械 sort 2
        CASE WHEN t_ban_2644.value IS NOT NULL THEN t_ban_2644.value || '%' ELSE '' END,  -- 恶魔 sort 3
        CASE WHEN t_ban_2647.value IS NOT NULL THEN t_ban_2647.value || '%' ELSE '' END,  -- 鱼人 sort 4
        CASE WHEN t_ban_2650.value IS NOT NULL THEN t_ban_2650.value || '%' ELSE '' END,  -- 野猪人 sort 5
        CASE WHEN t_ban_2651.value IS NOT NULL THEN t_ban_2651.value || '%' ELSE '' END,  -- 纳迦 sort 6
        CASE WHEN t_ban_2643.value IS NOT NULL THEN t_ban_2643.value || '%' ELSE '' END,  -- 野兽 sort 7
        CASE WHEN t_ban_2645.value IS NOT NULL THEN t_ban_2645.value || '%' ELSE '' END,  -- 龙 sort 8
        CASE WHEN t_ban_2648.value IS NOT NULL THEN t_ban_2648.value || '%' ELSE '' END,  -- 海盗 sort 11

        (ct.plain_text ->> 'zhCN')

    FROM card_asset_data cr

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

    -- 最小值 / 最大值 / 基础值 / 系数
    LEFT JOIN card_tag t_min      ON t_min.version_id      = p_version_id
        AND t_min.dbf_id      = cr.m_id AND t_min.tag_id      = 2674
    LEFT JOIN card_tag t_max      ON t_max.version_id      = p_version_id
        AND t_max.dbf_id      = cr.m_id AND t_max.tag_id      = 2795
    LEFT JOIN card_tag t_progress ON t_progress.version_id = p_version_id
        AND t_progress.dbf_id = cr.m_id AND t_progress.tag_id = 535
    LEFT JOIN card_tag t_base     ON t_base.version_id     = p_version_id
        AND t_base.dbf_id     = cr.m_id AND t_base.tag_id     = 2642

    -- ban 系数（10 个，按 card_race.sort_order 排列）
    LEFT JOIN card_tag t_ban_2643 ON t_ban_2643.version_id = p_version_id
        AND t_ban_2643.dbf_id = cr.m_id AND t_ban_2643.tag_id = 2643
    LEFT JOIN card_tag t_ban_2644 ON t_ban_2644.version_id = p_version_id
        AND t_ban_2644.dbf_id = cr.m_id AND t_ban_2644.tag_id = 2644
    LEFT JOIN card_tag t_ban_2645 ON t_ban_2645.version_id = p_version_id
        AND t_ban_2645.dbf_id = cr.m_id AND t_ban_2645.tag_id = 2645
    LEFT JOIN card_tag t_ban_2646 ON t_ban_2646.version_id = p_version_id
        AND t_ban_2646.dbf_id = cr.m_id AND t_ban_2646.tag_id = 2646
    LEFT JOIN card_tag t_ban_2647 ON t_ban_2647.version_id = p_version_id
        AND t_ban_2647.dbf_id = cr.m_id AND t_ban_2647.tag_id = 2647
    LEFT JOIN card_tag t_ban_2648 ON t_ban_2648.version_id = p_version_id
        AND t_ban_2648.dbf_id = cr.m_id AND t_ban_2648.tag_id = 2648
    LEFT JOIN card_tag t_ban_2649 ON t_ban_2649.version_id = p_version_id
        AND t_ban_2649.dbf_id = cr.m_id AND t_ban_2649.tag_id = 2649
    LEFT JOIN card_tag t_ban_2650 ON t_ban_2650.version_id = p_version_id
        AND t_ban_2650.dbf_id = cr.m_id AND t_ban_2650.tag_id = 2650
    LEFT JOIN card_tag t_ban_2651 ON t_ban_2651.version_id = p_version_id
        AND t_ban_2651.dbf_id = cr.m_id AND t_ban_2651.tag_id = 2651
    LEFT JOIN card_tag t_ban_2652 ON t_ban_2652.version_id = p_version_id
        AND t_ban_2652.dbf_id = cr.m_id AND t_ban_2652.tag_id = 2652

    -- 描述
    LEFT JOIN card_text ct ON ct.version_id = p_version_id
        AND ct.dbf_id = cr.m_id

    WHERE cr.version_id = p_version_id
      AND (p_dbf_ids IS NULL OR cr.m_id = ANY(p_dbf_ids));
END;
$$ LANGUAGE plpgsql STABLE;
