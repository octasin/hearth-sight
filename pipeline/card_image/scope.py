"""Export scope determination and cross-version change detection."""

import tomllib
from pathlib import Path


def read_state(state_path):
    """Read state.toml, return dict or None if missing/corrupt."""
    try:
        with open(state_path, "rb") as f:
            return tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError, OSError):
        return None


def determine_scope(conn, state, current_dir):
    """Return ("full"|"incremental", prev_version_id|None).

    Full export triggers:
    - state.toml doesn't exist
    - current/ has no .webp files
    - No previous different game version in PG
    """
    if state is None:
        return "full", None

    if not current_dir.exists() or not any(current_dir.glob("*.webp")):
        return "full", None

    with conn.cursor() as cur:
        cur.execute("SELECT id, version_name FROM version ORDER BY id DESC")
        all_versions = cur.fetchall()

    if len(all_versions) < 2:
        return "full", None

    latest_name = all_versions[0][1]
    prev_id = None
    for vid, vname in all_versions:
        if vname != latest_name:
            prev_id = vid
            break

    if prev_id is None:
        return "full", None

    return "incremental", prev_id


def detect_changes(conn, curr_vid, prev_vid):
    """Return set of dbf_ids that changed between versions.

    Checks four aspects:
    - New cards (dbf_id not in previous version)
    - Tags changed (card_tag table — does NOT touch card_raw JSONB)
    - export_text changed (card_text table)
    - name changed (card_locale table)
    """
    changed = set()
    with conn.cursor() as cur:
        # New cards
        cur.execute("""
            SELECT dbf_id FROM card_raw WHERE version_id = %s
            EXCEPT
            SELECT dbf_id FROM card_raw WHERE version_id = %s
        """, (curr_vid, prev_vid))
        changed.update(row[0] for row in cur.fetchall())

        # Tags changed (card_tag table)
        cur.execute("""
            SELECT curr.dbf_id
            FROM card_tag curr
            JOIN card_tag prev
              ON prev.version_id = %s
             AND prev.dbf_id = curr.dbf_id
             AND prev.tag_id = curr.tag_id
            WHERE curr.version_id = %s
              AND curr.tag_value IS DISTINCT FROM prev.tag_value
        """, (prev_vid, curr_vid))
        changed.update(row[0] for row in cur.fetchall())

        # New/removed tags (dbf_id has different tag count)
        cur.execute("""
            SELECT COALESCE(curr.dbf_id, prev.dbf_id)
            FROM (
                SELECT dbf_id, COUNT(*) as cnt
                FROM card_tag WHERE version_id = %s GROUP BY dbf_id
            ) curr
            FULL OUTER JOIN (
                SELECT dbf_id, COUNT(*) as cnt
                FROM card_tag WHERE version_id = %s GROUP BY dbf_id
            ) prev ON prev.dbf_id = curr.dbf_id
            WHERE curr.cnt IS DISTINCT FROM prev.cnt
        """, (curr_vid, prev_vid))
        changed.update(row[0] for row in cur.fetchall())

        # export_text changed (card_text table)
        cur.execute("""
            SELECT curr.dbf_id
            FROM card_text curr
            JOIN card_text prev
              ON prev.version_id = %s
             AND prev.dbf_id = curr.dbf_id
             AND prev.locale = curr.locale
            WHERE curr.version_id = %s
              AND curr.export_text IS DISTINCT FROM prev.export_text
            GROUP BY curr.dbf_id
        """, (prev_vid, curr_vid))
        changed.update(row[0] for row in cur.fetchall())

        # name changed (card_locale table)
        cur.execute("""
            SELECT curr.dbf_id
            FROM card_locale curr
            JOIN card_locale prev
              ON prev.version_id = %s
             AND prev.dbf_id = curr.dbf_id
             AND prev.locale = curr.locale
            WHERE curr.version_id = %s
              AND curr.name IS DISTINCT FROM prev.name
        """, (prev_vid, curr_vid))
        changed.update(row[0] for row in cur.fetchall())

    return changed
