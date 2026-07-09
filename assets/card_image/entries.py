"""Render entry generation — card loading, filtering, variant rules."""

from dataclasses import dataclass, field

# ── Data types ─────────────────────────────────────────────────────────────────

@dataclass
class Card:
    dbf_id: int
    guid: str
    set_id: int | None
    tags: dict[str, int]  # {tagId: tagValue, ...}
    card_type: int        # tag 202 value


@dataclass
class Entry:
    cardID: str
    premium: str          # "NORMAL" | "GOLDEN"
    width: int
    height: int
    useHeroStyle: bool
    useBattlegroundsStyle: bool
    outName: str          # "{dbf_id}" or "{dbf_id}_bgs"
    folder: str
    waitTime: float
    tags: dict[str, int]
    dbf_id: int


# ── Card type classification ──────────────────────────────────────────────────

BLACKLIST_TYPES = {6, 12, 22, 45}  # ENCHANTMENT, GAME_MODE_BUTTON, MOVE_MINION_HOVER_TARGET, PET

# ── Card loading ──────────────────────────────────────────────────────────────

def load_cards(conn, version_id, dbf_ids):
    """Load Card objects for the given dbf_ids.

    Returns list of Card sorted by dbf_id. Skips cards without a guid.
    """
    if not dbf_ids:
        return []

    with conn.cursor() as cur:
        cur.execute("""
            SELECT dbf_id, guid, set_id
            FROM card_raw
            WHERE version_id = %s
            ORDER BY dbf_id
        """, (version_id,))
        raw = {row[0]: (row[1], row[2]) for row in cur.fetchall()}

    all_tags = _load_all_tags(conn, version_id, tuple(sorted(raw.keys())))

    cards = []
    for dbf_id in sorted(dbf_ids):
        if dbf_id not in raw:
            continue
        guid, set_id = raw[dbf_id]
        if not guid:
            continue
        tags = all_tags.get(dbf_id, {})
        card_type = tags.get("202", 0)
        cards.append(Card(
            dbf_id=dbf_id,
            guid=guid,
            set_id=set_id,
            tags=tags,
            card_type=card_type,
        ))
    return cards


def _load_all_tags(conn, version_id, dbf_ids):
    """Load all tags for given card IDs in a single bulk query.

    Returns {dbf_id: {str(tag_id): tag_value}}.
    """
    if not dbf_ids:
        return {}
    with conn.cursor() as cur:
        cur.execute("""
            SELECT dbf_id, tag_id, tag_value
            FROM card_tag
            WHERE version_id = %s AND dbf_id = ANY(%s)
        """, (version_id, dbf_ids))
        tags = {}
        for dbf_id, tag_id, tag_value in cur.fetchall():
            tags.setdefault(dbf_id, {})[str(tag_id)] = tag_value
        return tags


# ── Variant rules ─────────────────────────────────────────────────────────────

def _is_bg_card(tags, set_id):
    """True if card gets GOLDEN premium (BG card with golden tag)."""
    return int(tags.get("1440", 0)) > 1 or set_id == 1453


def _get_variants(card):
    """Return list of (suffix, useHeroStyle, useBattlegroundsStyle) tuples.

    Priority (HERO exempt from all BG rules):
    1. HERO (card_type=3)         → 2 entries (normal + _hero)
    2. BG-native (set_id=1453)    → 1 entry, useBattlegroundsStyle=true
    3. Non-BG with tag 1440>0     → 2 entries (normal + _bgs)
    4. Default                    → 1 entry
    """
    card_type = card.card_type
    tags = card.tags
    set_id = card.set_id

    # HERO always rule 1 — 2 entries, exempt from BG
    if card_type == 3:
        return [
            ("", False, False),
            ("_hero", True, False),
        ]

    # BG-native (non-hero)
    if set_id == 1453:
        return [("", False, True)]

    tech_level = int(tags.get("1440", 0))
    if tech_level > 0:
        return [
            ("", False, False),
            ("_bgs", False, True),
        ]

    return [("", False, False)]


# ── Entry generation ──────────────────────────────────────────────────────────

def generate_entries(cards, blacklist_entries=None):
    """Generate render Entry objects for all exportable cards.

    Filters blacklist types and crash-confirmed cards. Returns list of Entry dicts.
    Each dict includes 'dbf_id' (not a change_card.json field, used by batching).
    """
    confirmed_cards = set()
    if blacklist_entries:
        confirmed_cards = {
            cid for cid, e in blacklist_entries.items()
            if e.get("status") == "confirmed"
        }

    entries = []
    filtered_blacklist = 0
    filtered_crash = 0

    for card in cards:
        if card.card_type in BLACKLIST_TYPES:
            filtered_blacklist += 1
            continue

        if card.guid in confirmed_cards:
            filtered_crash += 1
            continue

        is_golden = (
            int(card.tags.get("12", 0)) == 1
            and _is_bg_card(card.tags, card.set_id)
        )

        base = {
            "cardID": card.guid,
            "premium": "GOLDEN" if is_golden else "NORMAL",
            "width": 512,
            "height": 707,
            "dynamic": False,
            "noChange": False,
            "export": True,
            "folder": "export",
            "waitTime": 0.1,
            "tags": card.tags,
            "dbf_id": card.dbf_id,
        }

        for suffix, use_hero, use_bg in _get_variants(card):
            entries.append({
                **base,
                "useHeroStyle": use_hero,
                "useBattlegroundsStyle": use_bg,
                "outName": f"{card.dbf_id}{suffix}",
            })

    return entries, filtered_blacklist, filtered_crash
