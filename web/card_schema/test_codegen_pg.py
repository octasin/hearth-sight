"""Integration tests for card_schema codegen — real PG VIEW creation + data verification.

Uses test_codegen schema in the existing PG.  Creates minimal tables, generates
VIEW SQL, executes it, and asserts query results match expected values.
"""

import tomllib
from pathlib import Path

import psycopg2
import pytest

from src.server.card_schema.codegen import generate_view_sql

SCHEMA = "test_codegen"


# ── fixture: PG connection with test schema ──────────────────────────────────


@pytest.fixture(scope="module")
def pg():
    """Module-scoped PG connection with test_codegen schema.

    Test data:
      Card 1 (dbf_id=1): 火球术 MAGE LEGENDARY 4-cost collectible MURLOC
        keyword TAUNT (is_power_keyword), ref_keyword CHARGE
        MINION (CARDTYPE=4), BATTLEGROUNDS
      Card 2 (dbf_id=2): 英雄卡 NEUTRAL+MAGE+HUNTER 5-cost UNDEAD
        has hero_power → dbf_id=3, keyword TAUNT
      Card 3 (dbf_id=3): 英雄技能, tag_362=1 (reverse via target)
    """
    cfg_path = Path("config/pg_config.toml")
    if not cfg_path.exists():
        pytest.skip("PG config not found")
    with open(cfg_path, "rb") as f:
        cfg = tomllib.load(f)

    conn = psycopg2.connect(
        host=cfg["host"], port=cfg["port"], dbname=cfg["dbname"],
        user=cfg["user"], password=cfg["password"],
    )
    conn.autocommit = True

    cur = conn.cursor()
    cur.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
    cur.execute(f"CREATE SCHEMA {SCHEMA}")
    cur.execute(f"SET search_path TO {SCHEMA}")

    # ── tables ──
    cur.execute("""
        CREATE TABLE card_asset_data (
            m_id INTEGER PRIMARY KEY, set_id INTEGER,
            m_name TEXT, m_artistname TEXT, m_suggestionweight INTEGER
        )
    """)
    cur.execute("""
        CREATE TABLE card_tag (
            dbf_id INTEGER, tag_id INTEGER, origin_value INTEGER,
            is_reference BOOLEAN DEFAULT FALSE,
            is_power_keyword BOOLEAN DEFAULT FALSE,
            value INTEGER NOT NULL,
            ref_value INTEGER,
            PRIMARY KEY (dbf_id, tag_id)
        )
    """)
    cur.execute("""
        CREATE TABLE card_race (
            race_id INTEGER PRIMARY KEY, tag_id INTEGER NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT -1
        )
    """)
    cur.execute("""
        CREATE TABLE keyword_text (
            tag_id INTEGER PRIMARY KEY, sort_order INTEGER NOT NULL DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE tag_enum (
            enum_class TEXT NOT NULL, variant TEXT NOT NULL,
            value INTEGER NOT NULL, label TEXT NOT NULL,
            PRIMARY KEY (enum_class, variant, value)
        )
    """)

    # ── card_asset_data: 3 cards ──
    cur.execute("INSERT INTO card_asset_data VALUES (1, 3, '火球术', 'ALEX', 50)")
    cur.execute("INSERT INTO card_asset_data VALUES (2, 4, '英雄卡', 'BEN', 5)")
    cur.execute("INSERT INTO card_asset_data VALUES (3, NULL, '英雄技能', 'CARA', NULL)")

    # ── card_tag ──
    # Card 1
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (1, 48, 4, 4)")     # COST
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (1, 199, 4, 4)")    # CLASS=MAGE
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (1, 203, 5, 5)")    # RARITY=LEGENDARY
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (1, 321, 1, 1)")    # COLLECTIBLE
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (1, 200, 14, 14)")   # CARDRACE=MURLOC
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, is_power_keyword, is_reference, value, ref_value) VALUES (1, 190, 1, TRUE, FALSE, 1, NULL)")   # pk=1,r=0 → value=origin, ref=NULL
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, is_power_keyword, is_reference, value, ref_value) VALUES (1, 91, 1, FALSE, TRUE, 0, 1)")    # pk=0,r=1 → value=0, ref=origin
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (1, 202, 4, 4)")    # CARDTYPE=MINION
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (1, 251, 1, 1)")    # BATTLEGROUNDS

    # Card 2
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (2, 48, 5, 5)")     # COST
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (2, 199, 12, 12)")   # CLASS=NEUTRAL
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (2, 476, 12, 12)")   # MULTI_CLASS: MAGE(8)+HUNTER(4)
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (2, 362, 3, 3)")    # HERO_POWER→dbf_id=3
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (2, 200, 11, 11)")   # CARDRACE=UNDEAD
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, is_power_keyword, is_reference, value, ref_value) VALUES (2, 190, 1, TRUE, FALSE, 1, NULL)")   # TAUNT

    # Card 3: hero power, tag_362=1 (reverse via target — belongs to card 1)
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (3, 362, 1, 1)")    # HERO_POWER→dbf_id=1
    cur.execute("INSERT INTO card_tag (dbf_id, tag_id, origin_value, value) VALUES (3, 48, 2, 2)")     # COST=2

    # ── card_race ──
    cur.execute("INSERT INTO card_race VALUES (14, 14, 5)")   # MURLOC
    cur.execute("INSERT INTO card_race VALUES (11, 11, 0)")   # UNDEAD

    # ── keyword_text ──
    cur.execute("INSERT INTO keyword_text VALUES (190, 1)")   # TAUNT
    cur.execute("INSERT INTO keyword_text VALUES (91, 2)")    # CHARGE

    # ── tag_enum ──
    for cls_id, cls_name in [(1, "DEATHKNIGHT"), (2, "DRUID"), (3, "HUNTER"),
                              (4, "MAGE"), (5, "PALADIN"), (12, "NEUTRAL")]:
        cur.execute("INSERT INTO tag_enum VALUES ('TAG_CLASS', 's_classNames', %s, %s)", (cls_id, cls_name))
    for rar_id, rar_name in [(1, "COMMON"), (2, "RARE"), (3, "EPIC"), (4, "LEGENDARY"), (5, "FREE")]:
        cur.execute("INSERT INTO tag_enum VALUES ('TAG_RARITY', 's_rarityNames', %s, %s)", (rar_id, rar_name))
    for set_id, set_name in [(3, "经典"), (4, "基本")]:
        cur.execute("INSERT INTO tag_enum VALUES ('TAG_CARD_SET', 's_cardSetNames', %s, %s)", (set_id, set_name))
    cur.execute("INSERT INTO tag_enum VALUES ('TAG_RACE', 's_raceNames', 14, '鱼人')")
    cur.execute("INSERT INTO tag_enum VALUES ('TAG_RACE', 's_raceNames', 11, '亡灵')")
    # CARDTYPE for enum tag fill
    for ct_id, ct_name in [(4, "MINION"), (7, "SPELL")]:
        cur.execute("INSERT INTO tag_enum VALUES ('TAG_CARDTYPE', 's_cardTypeNames', %s, %s)", (ct_id, ct_name))

    yield conn, cur

    cur.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
    conn.close()


# ── helpers ──────────────────────────────────────────────────────────────────


def _build_and_query(schema, lock, card_asset_registry, pg, sql_check=None):
    conn, cur = pg
    sql = generate_view_sql(schema, lock, card_asset_registry)
    if sql_check is not None:
        assert sql_check in sql, f"expected SQL fragment not found"

    cur.execute(f"DROP VIEW IF EXISTS {SCHEMA}.card_field")
    view_sql = f"CREATE VIEW {SCHEMA}.card_field AS SELECT\n{sql}\nFROM {SCHEMA}.card_asset_data cr"
    cur.execute(view_sql)
    cur.execute("SELECT * FROM card_field ORDER BY dbf_id")
    rows = cur.fetchall()
    colnames = [desc[0] for desc in cur.description]
    return [dict(zip(colnames, row)) for row in rows]


def _schema(**fields):
    return {"tag_types": {}, "fields": fields}


def _lock(tag_types=None):
    """{tag_id_str: type_str or (type_str, bool_kind)}.  Always includes tag 48=number."""
    if tag_types is None:
        tag_types = {}
    tag_types = {"48": "number", **tag_types}
    tid = {}
    for s, spec in tag_types.items():
        if isinstance(spec, tuple):
            t, bk = spec
        else:
            t, bk = spec, None
        entry = {"type": t}
        if t == "boolean":
            entry["bool_kind"] = bk or "eq1"
        elif t == "enum":
            entry["enum_ref"] = "s_dummy"
        elif t == "bitfield":
            entry["enum_ref"] = "s_classNames"
        tid[s] = entry
    return {"tag": {"enum": {"s_classNames": "TAG_CLASS", "s_dummy": "TAG_DUMMY"}, "id": tid}}


def _card_asset_registry():
    return {"fields": {
        "m_name": {"type": "locale_string", "storage": "card_asset_data.m_name"},
        "m_artistName": {"type": "string", "storage": "card_asset_data.m_artistname"},
    }}


# ── direct: tag sources ─────────────────────────────────────────────────────


class TestDirectNumber:
    def test_cost(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), cost=_num(48)),
            _lock(), _card_asset_registry(), pg, sql_check="ct.tag_id = 48")
        assert rows[0]["cost"] == 4
        assert rows[1]["cost"] == 5

    def test_with_default(self, pg):
        # tag 999 doesn't exist → default 10
        rows = _build_and_query(
            _schema(dbf_id=_sid(), defval={"label": "x", "type": "number",
                    "source": {"source": "tag", "id": 999, "default": 10}}),
            _lock({"999": "number"}), _card_asset_registry(), pg,
            sql_check="COALESCE")
        assert rows[0]["defval"] == 10
        assert rows[1]["defval"] == 10


class TestDirectBoolean:
    def test_eq1(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), coll=_bool_src(321)),
            _lock({"321": "boolean"}), _card_asset_registry(), pg,
            sql_check="COALESCE")
        assert rows[0]["coll"] is True
        assert rows[1]["coll"] is False  # no tag 321

    def test_ge1(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), bg=_bool_src(251)),
            _lock({"251": ("boolean", "ge1")}), _card_asset_registry(), pg)
        assert rows[0]["bg"] is True   # tag_251=1
        assert rows[1]["bg"] is False


class TestDirectCardDataColumn:
    def test_int_column(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(),
                    weight={"label": "x", "type": "number",
                            "source": {"source": "card_data",
                                       "id": "card_asset_data.m_suggestionweight"}}),
            _lock(), _card_asset_registry(), pg,
            sql_check="cr.m_suggestionweight")
        assert rows[0]["weight"] == 50
        assert rows[1]["weight"] == 5


class TestDirectEnum:
    def test_stores_raw_int(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), rarity=_enum_src(203)),
            _lock({"203": "enum"}), _card_asset_registry(), pg)
        assert rows[0]["rarity"] == 5   # LEGENDARY
        assert rows[1]["rarity"] is None


class TestDirectCardData:
    def test_string(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), artist={"label": "x", "type": "string",
                    "source": {"source": "card_data", "id": "card_asset_data.m_artistname"}}),
            _lock(), _card_asset_registry(), pg)
        assert rows[0]["artist"] == "ALEX"
        assert rows[1]["artist"] == "BEN"


# ── check: boolean sources ──────────────────────────────────────────────────


class TestCheckBoolean:
    def test_positive(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), coll=_bool_chk(321)),
            _lock({"321": "boolean"}), _card_asset_registry(), pg, sql_check="EXISTS")
        assert rows[0]["coll"] is True
        assert rows[1]["coll"] is False

    def test_not(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), not_coll=_bool_chk(321, not_=True)),
            _lock({"321": "boolean"}), _card_asset_registry(), pg,
            sql_check="NOT EXISTS")
        assert rows[0]["not_coll"] is False
        assert rows[1]["not_coll"] is True

    def test_ge1(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), bg=_bool_chk(251)),
            _lock({"251": ("boolean", "ge1")}), _card_asset_registry(), pg)
        assert rows[0]["bg"] is True
        assert rows[1]["bg"] is False


class TestCheckNumber:
    def test_ge(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), high={"label": "x", "type": "boolean",
                    "sources": [[{"source": "tag", "id": 48, "ge": 5}]]}),
            _lock(), _card_asset_registry(), pg)
        assert rows[0]["high"] is False  # cost=4
        assert rows[1]["high"] is True   # cost=5

    def test_ge_le(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), mid={"label": "x", "type": "boolean",
                    "sources": [[{"source": "tag", "id": 48, "ge": 4, "le": 4}]]}),
            _lock(), _card_asset_registry(), pg)
        assert rows[0]["mid"] is True   # cost=4
        assert rows[1]["mid"] is False  # cost=5

    def test_in(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), pick={"label": "x", "type": "boolean",
                    "sources": [[{"source": "tag", "id": 48, "in": [3, 5]}]]}),
            _lock(), _card_asset_registry(), pg,
            sql_check="IN (3, 5)")
        assert rows[0]["pick"] is False  # cost=4
        assert rows[1]["pick"] is True   # cost=5


class TestCheckEnum:
    def test_in(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), is_mage={"label": "x", "type": "boolean",
                    "sources": [[{"source": "tag", "id": 199, "in": [4]}]]}),
            _lock({"199": "enum"}), _card_asset_registry(), pg,
            sql_check="IN (4)")
        assert rows[0]["is_mage"] is True   # MAGE
        assert rows[1]["is_mage"] is False  # NEUTRAL=12


class TestCheckBitfield:
    def test_in(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), has_mage={"label": "x", "type": "boolean",
                    "sources": [[{"source": "tag", "id": 476, "in": [4]}]]}),
            _lock({"476": "bitfield"}), _card_asset_registry(), pg,
            sql_check="&")
        assert rows[0]["has_mage"] is False  # no tag 476
        assert rows[1]["has_mage"] is True   # MAGE bit set


class TestCheckOrGroups:
    def test_or(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), cheap_or_bg={"label": "x", "type": "boolean",
                    "sources": [
                        [{"source": "tag", "id": 48, "le": 3}],
                        [{"source": "tag", "id": 251, "ge": 1}],
                    ]}),
            _lock({"251": "boolean"}), _card_asset_registry(), pg,
            sql_check="OR")
        assert rows[0]["cheap_or_bg"] is True   # bg
        assert rows[1]["cheap_or_bg"] is False  # neither cheap nor bg


class TestCheckCardData:
    def test_string_in(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), artist_is={"label": "x", "type": "boolean",
                    "sources": [[{"source": "card_data", "path": "card_asset_data.m_artistname",
                                  "in": ["ALEX", "BEN"]}]]}),
            _lock(), _card_asset_registry(), pg)
        assert rows[0]["artist_is"] is True
        assert rows[1]["artist_is"] is True

    def test_number_ge(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), heavy={"label": "x", "type": "boolean",
                    "sources": [[{"source": "card_data",
                                  "path": "card_asset_data.m_suggestionweight",
                                  "ge": 10}]]}),
            _lock(), _card_asset_registry(), pg)
        assert rows[0]["heavy"] is True   # weight=50
        assert rows[1]["heavy"] is False  # weight=5


# ── fill: label_set / enum_set ──────────────────────────────────────────────


class TestFillLabelSet:
    def test_single(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), tribes={"label": "x", "type": "label_set",
                    "sources": [[{"source": "tag", "id": 251, "name": "战棋"}]]}),
            _lock({"251": "boolean"}), _card_asset_registry(), pg,
            sql_check="战棋")
        assert rows[0]["tribes"] == ["战棋"]
        assert rows[1]["tribes"] == []


class TestFillEnumSet:
    def test_enum_tag(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), types={"label": "x", "type": "enum_set",
                    "sources": [[{"source": "tag", "id": 202}]]}),
            _lock({"202": "enum"}), _card_asset_registry(), pg,
            sql_check="value > 0")
        assert rows[0]["types"] == [4]    # MINION
        assert rows[1]["types"] == []

    def test_bitfield(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), multiclass={"label": "x", "type": "enum_set",
                    "sources": [[{"source": "tag", "id": 476}]]}),
            _lock({"476": "bitfield"}), _card_asset_registry(), pg,
            sql_check="&")
        assert rows[1]["multiclass"] == [3, 4]  # HUNTER, MAGE


# ── special ─────────────────────────────────────────────────────────────────


class TestSpecialKeyword:
    def test_keyword(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), kw=_kw("keyword")),
            _lock(), _card_asset_registry(), pg, sql_check="is_power_keyword")
        assert 190 in rows[0]["kw"]
        assert 190 in rows[1]["kw"]

    def test_ref_keyword(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), rkw=_kw("ref_keyword")),
            _lock(), _card_asset_registry(), pg, sql_check="is_reference = TRUE")
        assert 91 in rows[0]["rkw"]
        assert rows[1]["rkw"] == []


class TestSpecialRace:
    def test_race(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), race=_kw("race")),
            _lock(), _card_asset_registry(), pg, sql_check="card_race")
        assert rows[0]["race"] == [14]
        assert rows[1]["race"] == [11]


class TestSpecialClass:
    def test_single_and_multi(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(), cls=_kw("class")),
            _lock(), _card_asset_registry(), pg, sql_check="tag_id = 476")
        assert rows[0]["cls"] == [4]      # MAGE (single)
        assert rows[1]["cls"] == [3, 4]   # HUNTER, MAGE (multi)


class TestSpecialSet:
    def test_set_id(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_kw("set")),
            _lock(), _card_asset_registry(), pg, sql_check="cr.set_id")
        assert rows[0]["dbf_id"] == 3
        assert rows[1]["dbf_id"] == 4


class TestSpecialStandardWild:
    def test_standard(self, pg):
        lock = _lock()
        lock["set"] = {"standard": {"3": True, "4": False}}
        rows = _build_and_query(
            _schema(dbf_id=_kw("set"), std=_kw("standard")),
            lock, _card_asset_registry(), pg, sql_check="IN (3)")
        assert rows[0]["std"] is True
        assert rows[1]["std"] is False

    def test_standard_empty_when_no_lock(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_kw("set"), std=_kw("standard")),
            _lock(), _card_asset_registry(), pg)
        assert rows[0]["std"] is False
        assert rows[1]["std"] is False

    def test_wild(self, pg):
        lock = _lock()
        lock["set"] = {"wild": {"3": True, "4": True}}
        rows = _build_and_query(
            _schema(dbf_id=_kw("set"), wild=_kw("wild")),
            lock, _card_asset_registry(), pg)
        assert rows[0]["wild"] is True
        assert rows[1]["wild"] is True


# ── guard ────────────────────────────────────────────────────────────────────


class TestGuard:
    def test_hides_when_collectible_only(self, pg):
        rows = _build_and_query(
            _schema(dbf_id=_sid(),
                    cost={"label": "x", "type": "number",
                          "source": {"source": "tag", "id": 48},
                          "guard": [[{"source": "tag", "id": 321}]]}),
            _lock({"321": "boolean"}), _card_asset_registry(), pg,
            sql_check="ELSE NULL")
        assert rows[0]["cost"] == 4
        assert rows[1]["cost"] is None


# ── via ─────────────────────────────────────────────────────────────────────


class TestVia:
    def test_forward_hop(self, pg):
        """Card 2 tag_362=3 → target dbf_id=3 has tag 48 → check >= 1."""
        rows = _build_and_query(
            _schema(dbf_id=_sid(),
                    hero_has_cost={"label": "x", "type": "boolean",
                        "source": {"source": "tag", "id": 48, "ge": 1,
                                   "via": [{"tag": 362}]}}),
            _lock({"362": "card_id"}), _card_asset_registry(), pg,
            sql_check="ct_h0")
        assert rows[0]["hero_has_cost"] is False  # no tag_362 for card 1
        assert rows[1]["hero_has_cost"] is True   # card 3 has cost=2

    def test_reverse_hop(self, pg):
        """Card 1 is target of card 3's tag_362 → check card 3 has cost >= 1."""
        rows = _build_and_query(
            _schema(dbf_id=_sid(),
                    has_hero={"label": "x", "type": "boolean",
                        "source": {"source": "tag", "id": 48, "ge": 1,
                                   "via": [{"tag": 362, "reverse": True}]}}),
            _lock({"362": "card_id"}), _card_asset_registry(), pg,
            sql_check="COUNT")
        assert rows[0]["has_hero"] is True   # card 3→card 1, card 3 has cost=2
        assert rows[1]["has_hero"] is False  # no reverse match for card 2

    def test_multi_hop(self, pg):
        """Card 2 tag_362=3 → card 3 tag_362=1 → card 1 tag_48=4.

        2-hop chain: card 2 → card 3 → card 1 → check cost >= 3.
        """
        rows = _build_and_query(
            _schema(dbf_id=_sid(),
                    chain_cost={"label": "x", "type": "boolean",
                        "source": {"source": "tag", "id": 48, "ge": 3,
                                   "via": [{"tag": 362}, {"tag": 362}]}}),
            _lock({"362": "card_id"}), _card_asset_registry(), pg,
            sql_check="ct_h1")
        assert rows[0]["chain_cost"] is False  # card 1: no tag 362
        assert rows[1]["chain_cost"] is True   # card 2→3→1, card 1 cost=4


# ── helpers: field shorthand builders ────────────────────────────────────────


def _sid():
    """Set ID field — used as row anchor in all tests."""
    return {"label": "DBF ID", "type": "id", "special": "set"}


def _kw(name):
    """Special field shorthand."""
    if name == "set":
        t = "id"
    elif name in ("standard", "wild"):
        t = "boolean"
    else:
        t = "enum_set"
    return {"label": name, "type": t, "special": name}


def _num(tag_id):
    return {"label": "x", "type": "number", "source": {"source": "tag", "id": tag_id}}


def _bool_src(tag_id):
    return {"label": "x", "type": "boolean", "source": {"source": "tag", "id": tag_id}}


def _bool_chk(tag_id, not_=False):
    entry = {"source": "tag", "id": tag_id}
    if not_:
        entry["not"] = True
    return {"label": "x", "type": "boolean", "sources": [[entry]]}


def _enum_src(tag_id):
    return {"label": "x", "type": "enum", "source": {"source": "tag", "id": tag_id}}
