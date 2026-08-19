-- card_stats(dbf_id, version_id) → TEXT
-- 按 stats.py 的条件逻辑，为单卡生成紧凑属性字符串。
-- 顺序：鲜血符文 → 冰霜符文 → 邪恶符文 → 酒馆等级 → 费用 → 攻击 → 生命 → 护甲 → 低分护甲 → 双打护甲
-- 不满足显示条件的字段跳过。全部不符合返回 NULL。

CREATE OR REPLACE FUNCTION card_stats(p_dbf_id INT, p_version_id INT) RETURNS TEXT AS $$
DECLARE
    v_card_type    INT;
    v_set_id       INT;
    v_is_bg        BOOL;
    v_cost         INT;
    v_atk          INT;
    v_health       INT;
    v_armor        INT;
    v_blood        INT;
    v_frost        INT;
    v_unholy       INT;
    v_tech         INT;
    v_low_armor    INT;
    v_duos_armor   INT;
    parts          TEXT[] := '{}';
BEGIN
    -- 取值：一次查询拉齐所有需要的 tag
    SELECT
        MAX(CASE WHEN ct.tag_id = 202 THEN ct.value END),   -- card_type
        MAX(CASE WHEN ct.tag_id = 48  THEN ct.value END),   -- cost
        MAX(CASE WHEN ct.tag_id = 47  THEN ct.value END),   -- atk
        MAX(CASE WHEN ct.tag_id = 45  THEN ct.value END),   -- health
        MAX(CASE WHEN ct.tag_id = 292 THEN ct.value END),   -- armor
        MAX(CASE WHEN ct.tag_id = 2196 THEN ct.value END),  -- blood rune
        MAX(CASE WHEN ct.tag_id = 2197 THEN ct.value END),  -- frost rune
        MAX(CASE WHEN ct.tag_id = 2198 THEN ct.value END),  -- unholy rune
        MAX(CASE WHEN ct.tag_id = 1440 THEN ct.value END),  -- tech_level
        MAX(CASE WHEN ct.tag_id = 2954 THEN ct.value END),  -- bg_low_armor
        MAX(CASE WHEN ct.tag_id = 3206 THEN ct.value END)   -- bg_duos_armor
    INTO v_card_type, v_cost, v_atk, v_health, v_armor,
         v_blood, v_frost, v_unholy, v_tech, v_low_armor, v_duos_armor
    FROM card_tag ct
    WHERE ct.version_id = p_version_id
      AND ct.dbf_id     = p_dbf_id
      AND ct.tag_id     = ANY(ARRAY[48, 47, 45, 292, 2196, 2197, 2198, 1440, 2954, 3206, 202]);

    -- set_id
    SELECT cs.set_id INTO v_set_id
    FROM card_set cs
    WHERE cs.version_id = p_version_id AND cs.dbf_id = p_dbf_id;

    -- is_bg_minion: MINION(4) AND (有 TECH_LEVEL 或 set_id = BATTLEGROUNDS(1453))
    v_is_bg := (v_card_type = 4) AND (v_tech > 0 OR v_set_id = 1453);

    -- 按顺序拼
    IF v_blood > 0 THEN
        parts := array_append(parts, repeat('♦️', v_blood));
    END IF;
    IF v_frost > 0 THEN
        parts := array_append(parts, repeat('🔵', v_frost));
    END IF;
    IF v_unholy > 0 THEN
        parts := array_append(parts, repeat('🟩', v_unholy));
    END IF;
    IF v_tech > 0 THEN
        parts := array_append(parts, v_tech || '星');
    END IF;

    -- cost: bg_minion 不显示
    IF NOT v_is_bg AND v_cost > 0 THEN
        parts := array_append(parts, v_cost || '费');
    END IF;

    -- atk: WEAPON(7)/MINION(4)/MERCENARY(23) 或值>0
    IF v_card_type IN (4, 7, 23) OR COALESCE(v_atk, 0) > 0 THEN
        parts := array_append(parts, v_atk || '攻');
    END IF;

    -- health: HERO(3)/MINION(4)/WEAPON(7)/LOCATION(39)/MERCENARY(23) 或值>0
    IF v_card_type IN (3, 4, 7, 23, 39) OR COALESCE(v_health, 0) > 0 THEN
        parts := array_append(parts, v_health || '血');
    END IF;

    -- armor: HERO(3) 或值>0
    IF v_card_type = 3 OR COALESCE(v_armor, 0) > 0 THEN
        parts := array_append(parts, v_armor || '甲');
    END IF;

    -- bg armor 变体
    IF v_low_armor > 0 THEN
        parts := array_append(parts, v_low_armor || '甲[<6k]');
    END IF;
    IF v_duos_armor > 0 THEN
        parts := array_append(parts, v_duos_armor || '甲[duos]');
    END IF;

    IF array_length(parts, 1) IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN array_to_string(parts, ' · ');
END;
$$ LANGUAGE plpgsql STABLE;
