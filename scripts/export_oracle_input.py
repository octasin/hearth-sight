"""导出 oracle 输入：PG 最新版本的卡数据 + tags + 游戏 Strings 表 → oracle_input.json。

- cards:    全量 CARD 表（name/textInHand/targetArrowText ×14 locale），供 GameDbf 按
            dbfId 引用查名/查文本（Zombeast/MultipleEntityNames 等引用型 builder 用）
- targets:  全量待渲染卡（dbfId/builderType/noteMiniGuid/tags）
- strings:  GAMEPLAY + GLOBAL ×14 locale（GameStrings.Get/种族串真值）

用法: uv run scripts/export_oracle_input.py   (在 lab/2026-08-21-card-text-oracle/ 下)
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # 仓库根，导入 src.infra

from src.infra.pg import get_pg_connection_with_retry, register_types  # noqa: E402
from src.infra.paths import paths  # noqa: E402

OUT_DIR = paths.root() / "artifacts" / "card_text_oracle"

# 与 C# stub 的 Locale 枚举序一致（enUS=0 ... thTH=13）
LOCALES = ["enUS", "zhCN", "zhTW", "koKR", "jaJP", "frFR", "deDE", "ruRU",
           "itIT", "ptBR", "esES", "esMX", "plPL", "thTH"]


def loc_dict(composite) -> dict:
    """locale_text 复合列（namedtuple）→ dict；None → 空。"""
    if composite is None:
        return {}
    d = composite._asdict()
    return {k: (v or "") for k, v in d.items()}


def load_strings_table(locale: str, name: str) -> dict:
    """读游戏 Strings/<locale>/<name>.txt —— 与游戏 StringTable.LoadEntry 同规则：
    tab 分隔、跳注释/短行、trim、DecodeWhitespaces。"""
    path = paths.game() / "Strings" / locale / f"{name}.txt"
    result = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="\t"):
            if len(row) < 2:
                continue
            key, value = row[0], row[1].strip()
            if not key or key.startswith("#"):
                continue
            result[key] = value.replace("\\n", "\n").replace("\\t", "\t")
    return result


def main():
    conn = get_pg_connection_with_retry(None)
    register_types(conn)
    cur = conn.cursor()

    cur.execute("SELECT id, version_name FROM version ORDER BY id DESC LIMIT 1")
    version_id, version_name = cur.fetchone()
    print(f"version {version_id} = {version_name}")

    # 坏行预扫：v322 曾发现 card_asset_data 某行 locale 成员含非法 UTF-8 字节
    # （单字节原位改写，取证见 NOTES.md），psycopg2 全表 fetch 会崩。
    # textsend() 走二进制通道不校验编码，可无损取原始字节。
    cur.execute(
        """SELECT m_id, encode(textsend(m_textinhand::text), 'hex'),
                  encode(textsend(m_name::text), 'hex'),
                  encode(textsend(m_targetarrowtext::text), 'hex')
           FROM card_asset_data WHERE version_id = %s""",
        (version_id,),
    )
    bad_ids = set()
    for m_id, *hexes in cur.fetchall():
        for h in hexes:
            try:
                bytes.fromhex(h).decode("utf-8")
            except UnicodeDecodeError:
                bad_ids.add(m_id)
                break
    print(f"encoding pre-scan: {len(bad_ids)} bad rows {sorted(bad_ids) if bad_ids else ''}")

    def member_hex(dbf_id, col):
        """坏行专用：按成员取原始字节，坏字节替换为 U+FFFD。"""
        exprs = ", ".join(f"""encode(textsend(({col})."{loc}"), 'hex')""" for loc in LOCALES)
        cur.execute(
            f"""SELECT {exprs}
                FROM card_asset_data WHERE version_id = %s AND m_id = %s""",
            (version_id, dbf_id),
        )
        row = cur.fetchone()
        return {
            loc: bytes.fromhex(h).decode("utf-8", errors="replace")
            for loc, h in zip(LOCALES, row)
        }

    cur.execute(
        """SELECT m_id, m_name, m_textinhand, m_targetarrowtext
           FROM card_asset_data WHERE version_id = %s AND m_id != ALL(%s)
           ORDER BY m_id""",
        (version_id, list(bad_ids)),
    )
    cards = {}
    for m_id, name, text, arrow in cur.fetchall():
        cards[str(m_id)] = {
            "name": loc_dict(name),
            "textInHand": loc_dict(text),
            "targetArrowText": loc_dict(arrow),
        }
    for m_id in sorted(bad_ids):
        print(f"  [bad-utf8 row {m_id}] via textsend fallback (U+FFFD)")
        cards[str(m_id)] = {
            "name": member_hex(m_id, "m_name"),
            "textInHand": member_hex(m_id, "m_textinhand"),
            "targetArrowText": member_hex(m_id, "m_targetarrowtext"),
        }
    print(f"cards: {len(cards)}")

    cur.execute(
        "SELECT dbf_id, tag_id, value FROM card_tag WHERE version_id = %s",
        (version_id,),
    )
    tags = {}
    for dbf_id, tag_id, value in cur.fetchall():
        tags.setdefault(dbf_id, {})[str(tag_id)] = value

    cur.execute(
        """SELECT m_id, m_cardtextbuildertype, m_noteminiguid
           FROM card_asset_data WHERE version_id = %s ORDER BY m_id""",
        (version_id,),
    )
    targets = [
        {"dbfId": m_id, "type": t or 0, "noteMiniGuid": g or "", "tags": tags.get(m_id, {})}
        for m_id, t, g in cur.fetchall()
    ]
    print(f"targets: {len(targets)}")

    # GameDbf.KeywordText（DYNAMIC_KEYWORD builder 用）——name/text/ref_text 为 locale_text
    cur.execute("SELECT tag_id, name, text, ref_text FROM keyword_text")
    keyword_text = [
        {"tag": t, "name": loc_dict(n), "text": loc_dict(x), "refText": loc_dict(r)}
        for t, n, x, r in cur.fetchall()
    ]
    print(f"keyword_text: {len(keyword_text)}")
    conn.close()

    strings = {}
    for table in ("GAMEPLAY", "GLOBAL"):
        strings[table] = {loc: load_strings_table(loc, table) for loc in LOCALES}
        print(f"strings {table}: " + ", ".join(f"{loc}={len(strings[table][loc])}" for loc in LOCALES[:3]) + " ...")

    out = {
        "version_id": version_id,
        "version_name": version_name,
        "locales": LOCALES,
        "cards": cards,
        "targets": targets,
        "keywordText": keyword_text,
        "strings": strings,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUT_DIR / "oracle_input.json"
    dest.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
