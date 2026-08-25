"""all_cards.py — card_view_all_cards 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag


# 所需 tag_id 列表
TAG_IDS = [
    GameTag.COST, GameTag.ATK, GameTag.HEALTH, GameTag.ARMOR,          # cost, atk, health, armor
    GameTag.CLASS, GameTag.CARD_TYPE, GameTag.RARITY, GameTag.RACE,       # class, card_type, rarity, race
    GameTag.MULTI_CLASS, GameTag.SPELL_SCHOOL,                # multi_class, spell_school
    GameTag.TECH_LEVEL, GameTag.DK_BLOOD, GameTag.DK_FROST, GameTag.DK_UNHOLY,   # tech_level, blood, frost, unholy
    GameTag.BG_LOW_ARMOR, GameTag.BG_DUOS_ARMOR,               # bg_low_armor, bg_duos_armor
]


def build(cur, dbf_ids: list[int], vid: int) -> list[dict]:
    if not dbf_ids:
        return []

    all_tag_ids = list(TAG_IDS)
    all_tag_ids.extend(common.secondary_race_tag_ids())

    tags = common.batch_card_tag(cur, vid, dbf_ids, all_tag_ids)
    names = common.batch_asset_data(cur, vid, dbf_ids)
    sets = common.batch_card_set(cur, vid, dbf_ids)
    texts = common.batch_card_text(cur, vid, dbf_ids)

    rows = []
    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))
        sid = sets.get(dbf)

        ct = t.get(202)
        rv = t.get(203)
        cv = t.get(199)
        mc = t.get(GameTag.MULTI_CLASS, 0) or 0
        race_v = t.get(200)
        ss = t.get(1635)

        # ── stats ──
        blood = t.get(GameTag.DK_BLOOD, 0) or 0
        frost = t.get(GameTag.DK_FROST, 0) or 0
        unholy = t.get(GameTag.DK_UNHOLY, 0) or 0
        tech = t.get(GameTag.TECH_LEVEL, 0) or 0
        cost = t.get(GameTag.COST, 0) or 0
        atk = t.get(GameTag.ATK, 0) or 0
        hp = t.get(GameTag.HEALTH, 0) or 0
        armor = t.get(GameTag.ARMOR, 0) or 0
        low_a = t.get(GameTag.BG_LOW_ARMOR, 0) or 0
        duos_a = t.get(GameTag.BG_DUOS_ARMOR, 0) or 0

        parts = []
        if blood:
            parts.append("♦️" * blood)
        if frost:
            parts.append("\U0001f535" * frost)
        if unholy:
            parts.append("\U0001f7e9" * unholy)
        if tech:
            parts.append(f"{tech}星")
        if not (ct == 4 and (tech > 0 or sid == 1453)):
            parts.append(f"{cost}费")
        if ct in (4, 7, 23) or atk > 0:
            parts.append(f"{atk}攻")
        if ct in (3, 4, 7, 23, 39) or hp > 0:
            parts.append(f"{hp}血")
        if ct == 3 or armor > 0:
            parts.append(f"{armor}甲")
        if low_a:
            parts.append(f"{low_a}甲[<6k]")
        if duos_a:
            parts.append(f"{duos_a}甲[duos]")

        # ── card_type chip ──
        ct_label = common.enum_label("s_cardTypeNames", ct)

        # ── rarity chip ──
        r_label = common.enum_label("s_rarityNames", rv)

        # ── class chips ──
        cls_html = ""
        if mc > 0:
            chips = []
            for b in range(32):
                if (mc >> b) & 1:
                    lbl = common.enum_label("s_classNames", b + 1)
                    if lbl:
                        chips.append(common.chip_class(lbl))
            cls_html = " ".join(chips)
        if not cls_html:
            cl = common.enum_label("s_classNames", cv)
            cls_html = common.chip_class(cl)

        # ── race chips ──
        race_chips: list[tuple[str, int, int, int]] = []
        race_ids: list[int] = []  # 原始种族 id 集（compare chip 判据用，先于套壳）
        rl2 = common.enum_label("s_raceNames", race_v)
        if rl2 and race_v and race_v > 0:
            so = common.race_sort_order(race_v)
            race_chips.append((rl2, 0, so, race_v))
            race_ids.append(race_v)
        for srid in common.secondary_race_tag_ids():
            sv = t.get(srid, 0) or 0
            if sv > 0:
                sl = common.enum_label("s_raceNames", sv)
                if sl:
                    so2 = common.race_sort_order(sv)
                    race_chips.append((sl, 0, so2, sv))
                    race_ids.append(sv)  # 与展示对齐：无 label 不产 chip 也不进 raw
        race_chips.sort(key=lambda x: (x[1], x[2], x[3]))
        race_html = " ".join(common.chip_race(lbl) for lbl, _, _, _ in race_chips)

        # ── spell school ──
        ss_label = common.enum_label("s_spellSchoolNames", ss)

        # ── card_set ──
        set_label = common.enum_label("s_cardSetNames", sid) or ""

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "name": nm[0] or "",
            "stats": "".join(parts),
            "card_type": common.chip_ct(ct_label),
            "rarity": common.chip_rarity(r_label),
            "class": cls_html,
            "race": race_html,
            "spell_school": common.chip_spell_school(ss_label),
            "card_set": set_label,
            "card_text": texts.get(dbf) or "",
            # chip 列原始值（K_raw 约定）：compare 先比 raw 定 changed 再套壳；
            # search 路径不消费（列配置未声明即不显示）。class 用 (域, 值) 元组
            # 区分 multi-class 位掩码与单职业值（两域数值可撞）
            "card_type_raw": ct,
            "rarity_raw": rv,
            "class_raw": (1, mc) if mc > 0 else (0, cv),
            "race_raw": sorted(race_ids),
            "spell_school_raw": ss,
        })

    return rows
