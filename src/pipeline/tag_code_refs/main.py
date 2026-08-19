"""tag_code_refs pipeline — extract GAME_TAG code references from decompiled C#.

Two-pass algorithm. See specs/pipeline/tag_code_refs/spec.md for the full design.
"""

import logging
import re
from datetime import datetime, timezone
from pathlib import Path

from src.infra.enum_extractor import enum_extractor
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.paths import paths
from src.infra.version_check import get_current_version, toml_is_fresh

_log = logging.getLogger(__name__)

FULL_CS_DIR = paths.root() / "artifacts" / "full_cs"
OUTPUT_PATH = paths.root() / "artifacts" / "tag_code_refs.toml"
MIN_BODY_LINES = 4
GAME_TAG_PATTERN = re.compile(r"GAME_TAG\.(\w+)")
METHOD_NAME_PATTERN = re.compile(r"(\w+)\s*\(")


def _extract_method_name(line: str) -> str | None:
    """Extract method name from a C# signature line. Returns None if not found."""
    m = METHOD_NAME_PATTERN.search(line)
    return m.group(1) if m else None


# ============================================================
# Pass 1: string & comment scanning
# ============================================================

class _Range:
    __slots__ = ("start", "end")
    def __init__(self, start: int, end: int):
        self.start = start
        self.end = end


def _scan_strings_and_comments(text: str) -> tuple[list[_Range], list[_Range]]:
    """Single-pass state machine: collect all string literal and comment ranges.

    Interpolated strings ($\"...\") are split at {code} hole boundaries —
    only the literal text segments are recorded, not the code holes.
    """
    strings: list[_Range] = []
    comments: list[_Range] = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]

        # /* */ multi-line comment
        if ch == '/' and i + 1 < n and text[i + 1] == '*':
            start = i
            i += 2
            while i < n - 1 and not (text[i] == '*' and text[i + 1] == '/'):
                i += 1
            i += 2
            comments.append(_Range(start, i))
            continue

        # // single-line comment
        if ch == '/' and i + 1 < n and text[i + 1] == '/':
            start = i
            i += 2
            while i < n and text[i] != '\n':
                i += 1
            comments.append(_Range(start, i))
            continue

        # @"" verbatim string
        if ch == '@' and i + 1 < n and text[i + 1] == '"':
            start = i
            i += 2
            while i < n:
                if text[i] == '"' and i + 1 < n and text[i + 1] == '"':
                    i += 2
                elif text[i] == '"':
                    i += 1
                    break
                else:
                    i += 1
            strings.append(_Range(start, i))
            continue

        # $"..." interpolated string — split at {code} holes
        if ch == '$' and i + 1 < n and text[i + 1] == '"':
            i += 2
            seg_start = i
            depth = 0
            while i < n:
                c = text[i]
                if c == '\\' and i + 1 < n:
                    i += 2
                    continue
                if c == '{':
                    if depth == 0 and i > seg_start:
                        strings.append(_Range(seg_start, i))
                    depth += 1
                elif c == '}':
                    if depth > 0:
                        depth -= 1
                        if depth == 0:
                            seg_start = i + 1
                elif c == '"' and depth == 0:
                    if i > seg_start:
                        strings.append(_Range(seg_start, i))
                    i += 1
                    break
                i += 1
            continue

        # "..." regular string
        if ch == '"':
            start = i
            i += 1
            while i < n:
                if text[i] == '\\' and i + 1 < n:
                    i += 2
                    continue
                if text[i] == '"':
                    i += 1
                    break
                i += 1
            strings.append(_Range(start, i))
            continue

        # 'c' char literal
        if ch == "'":
            start = i
            i += 1
            if i < n and text[i] == '\\':
                i += 1
            if i < n:
                i += 1
            if i < n and text[i] == "'":
                i += 1
            strings.append(_Range(start, i))
            continue

        i += 1

    return strings, comments


def _inside_any(pos: int, ranges: list[_Range]) -> bool:
    """Binary search: is pos covered by any range?"""
    lo, hi = 0, len(ranges)
    while lo < hi:
        mid = (lo + hi) // 2
        r = ranges[mid]
        if pos < r.start:
            hi = mid
        elif pos >= r.end:
            lo = mid + 1
        else:
            return True
    return False


# ============================================================
# Pass 2a: clean brace scan
# ============================================================

def _clean_braces(
    lines: list[str],
    string_ranges: list[_Range],
    comment_ranges: list[_Range],
) -> list[tuple[int, bool]]:
    """Collect { } positions, filtering those inside strings/comments.

    Returns [(line_no, is_open), ...] in file order.
    """
    braces: list[tuple[int, bool]] = []
    offset = 0
    for line_no, line in enumerate(lines, 1):
        for col, ch in enumerate(line):
            if ch in ('{', '}'):
                pos = offset + col
                if not _inside_any(pos, string_ranges) and not _inside_any(pos, comment_ranges):
                    braces.append((line_no, ch == '{'))
        offset += len(line)
    return braces


# ============================================================
# Pass 2b: clean GAME_TAG scan
# ============================================================

def _clean_hits(
    text: str,
    string_ranges: list[_Range],
    comment_ranges: list[_Range],
    enum_reverse: dict[str, int],
) -> list[tuple[int, int, str]]:
    """Scan GAME_TAG.XXX references, filter those in strings/comments.

    Returns [(tag_id, line_no, enum_name), ...].
    """
    hits: list[tuple[int, int, str]] = []
    for m in GAME_TAG_PATTERN.finditer(text):
        pos = m.start()
        if _inside_any(pos, string_ranges) or _inside_any(pos, comment_ranges):
            continue
        enum_name = m.group(1)
        tag_id = enum_reverse.get(enum_name)
        if tag_id is None:
            continue
        line_no = text[:pos].count('\n') + 1
        hits.append((tag_id, line_no, enum_name))
    return hits


# ============================================================
# Pass 2c: scope index
# ============================================================

class _Scope:
    __slots__ = ("depth_before", "start_line", "end_line", "sig_start", "parent")
    def __init__(self, depth_before, start_line, end_line, sig_start, parent):
        self.depth_before = depth_before
        self.start_line = start_line
        self.end_line = end_line
        self.sig_start = sig_start
        self.parent = parent


def _build_scopes(braces: list[tuple[int, bool]], lines: list[str]) -> list[_Scope]:
    """Build scope tree from clean brace sequence."""
    scopes: list[_Scope] = []
    stack: list[tuple[int, int, int, _Scope | None]] = []

    for line_no, is_open in braces:
        if is_open:
            sig_start = line_no
            for si in range(line_no - 2, max(line_no - 10, -1), -1):
                stripped = lines[si].rstrip()
                if stripped == "":
                    continue
                if stripped.strip() in ("}", "};") or stripped.strip().startswith("}"):
                    break
                sig_start = si + 1
            depth = len(stack)
            parent = stack[-1][3] if stack else None
            stack.append((depth, line_no, sig_start, parent))
        else:
            if stack:
                depth_before, start_line, sig_start, parent = stack.pop()
                scopes.append(_Scope(depth_before, start_line, line_no, sig_start, parent))

    # expression-bodied members (=> without changing brace depth)
    for line_no, line in enumerate(lines, 1):
        if '=>' in line and line.count('{') == line.count('}'):
            scopes.append(_Scope(-1, line_no, line_no, line_no, None))

    return scopes


def _find_scope(line_no: int, scopes: list[_Scope], file_len: int) -> tuple[_Scope | None, _Scope | None]:
    """Find the most meaningful scope containing line_no.

    Returns (snippet_scope, title_scope).  snippet_scope is the deepest
    qualifying scope (used for code extraction).  title_scope is the
    shallowest qualifying scope (used for display — points to method
    signature line via sig_start).

    Candidates sorted deepest-first.  Skip root scopes (80%+ of file) and
    control-flow blocks (< MIN_BODY_LINES lines).
    """
    candidates = [s for s in scopes if s.sig_start <= line_no <= s.end_line]
    if not candidates:
        return None, None

    candidates.sort(key=lambda s: s.depth_before, reverse=True)

    # snippet scope: deepest qualifying
    snippet = None
    for s in candidates:
        body = s.end_line - s.start_line + 1
        if body > file_len * 0.8 and s.parent is None:
            continue
        if body >= MIN_BODY_LINES:
            snippet = s
            break

    if snippet is None:
        for s in reversed(candidates):
            if s.end_line - s.start_line + 1 <= file_len * 0.8:
                snippet = s
                break

    # title scope: shallowest qualifying (→ method-level)
    title = None
    for s in reversed(candidates):
        body = s.end_line - s.start_line + 1
        if body > file_len * 0.8 and s.parent is None:
            continue
        if body >= MIN_BODY_LINES:
            title = s
            break

    if title is None:
        title = snippet

    return snippet, title


# ============================================================
# Pass 2e: snippet extraction
# ============================================================

def _extract(lines: list[str], hit_line: int, scope: _Scope | None) -> tuple[str, int, int]:
    """Extract code snippet for a hit. Returns (code, start_1based, end_1based)."""
    if scope is None:
        hit_idx = hit_line - 1
        start = hit_idx
        for i in range(hit_idx - 1, max(hit_idx - 4, -1), -1):
            if lines[i].strip() == "":
                break
            start = i
        end = hit_idx
        for i in range(hit_idx + 1, min(hit_idx + 4, len(lines))):
            if lines[i].strip() == "":
                break
            end = i
    else:
        start = scope.sig_start - 1
        end = scope.end_line - 1

    code = "".join(lines[start: end + 1])
    return code, start + 1, end + 1


# ============================================================
# Pass 2f: TOML output (references only, no code content)
# ============================================================

def _write_toml(
    hits_by_tag: dict[int, list[tuple[list[int], str, str, str, int, int]]],
    tracker: ErrorTracker,
    version_name: str = "",
    core_hash_value: str = "",
):
    """Write tag_code_refs.toml — references only (file + lines + range + title).

    hits_by_tag: {tag_id: [(lines, file, enum_name, title, start, end), ...]}
    Code content is NOT stored — consumers read it from artifacts/full_cs/<file>.
    """
    import tomli_w

    generated_at = datetime.now(timezone.utc).isoformat()

    data: dict[str, object] = {
        "metadata": {
            "version": version_name,
            "core_hash": core_hash_value,
            "generated_at": generated_at,
        },
    }

    for tag_id in sorted(hits_by_tag):
        section_list: list[dict[str, object]] = []
        for lines_list, file, _enum_name, title, start_line, end_line in hits_by_tag[tag_id]:
            section_list.append({
                "file": file,
                "lines": lines_list,
                "snippet_start": start_line,
                "snippet_end": end_line,
                "title": title,
            })
        data[str(tag_id)] = {"sections": section_list}

    # Build TOML content — prepend comments manually, then dump data
    comment_lines = [
        "# tag_code_refs — auto-generated by pipeline/tag_code_refs",
        "# code content is NOT stored here — see artifacts/full_cs/<file>",
        f"# {generated_at}",
        "",
    ]
    body = tomli_w.dumps(data)
    content = "\n".join(comment_lines) + body

    tmp = OUTPUT_PATH.with_suffix(".tmp")
    old_path = OUTPUT_PATH.with_suffix(".old.toml")
    if OUTPUT_PATH.exists():
        try:
            OUTPUT_PATH.replace(old_path)
        except OSError as e:
            _log.warning("Failed to backup old tag_code_refs.toml: %s", e)
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(OUTPUT_PATH)
    tracker.info(f"Written {len(hits_by_tag)} tag sections => {OUTPUT_PATH}")


# ============================================================
# main
# ============================================================

def run():
    logger = setup_logger("tag_code_refs")
    tracker = ErrorTracker(logger)

    # Step 1: version detection
    version_name, core_hash_value = get_current_version(tracker)
    if toml_is_fresh(OUTPUT_PATH, version_name, core_hash_value):
        tracker.info("Already processed — skipping")
        tracker.summary_and_exit()
        return

    # Step 2: load GAME_TAG enum
    game_tag = enum_extractor.extract("GAME_TAG")
    if enum_extractor.is_error(game_tag):
        tracker.fatal(
            f"enum_extractor.extract('GAME_TAG') failed: {enum_extractor.error_message(game_tag)}",
            toast_title="tag_code_refs fatal",
        )
    enum_reverse: dict[str, int] = {v: k for k, v in game_tag.items()}
    tracker.info(f"Loaded {len(game_tag)} GAME_TAG entries")

    # Step 3: check full_cs directory
    if not FULL_CS_DIR.is_dir():
        tracker.warn(f"{FULL_CS_DIR} not found — writing empty output")
        _write_toml({}, tracker, version_name, core_hash_value)
        tracker.summary_and_exit()
        return

    cs_files = sorted(FULL_CS_DIR.glob("*.cs"))
    tracker.info(f"Processing {len(cs_files)} .cs files")

    # Step 4: per-file Pass 1 + Pass 2
    # {tag_id: [(lines, file, enum_name, title, snippet_start, snippet_end), ...]}
    hits_by_tag: dict[int, list[tuple[list[int], str, str, str, int, int]]] = {}

    for fpath in cs_files:
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            _log.error("Failed to read %s — skipping file: %s", fpath.name, e)
            continue
        lines = text.splitlines(keepends=True)

        # Pass 1
        str_ranges, cmt_ranges = _scan_strings_and_comments(text)

        # Pass 2a
        braces = _clean_braces(lines, str_ranges, cmt_ranges)

        # Pass 2b
        file_hits = _clean_hits(text, str_ranges, cmt_ranges, enum_reverse)
        if not file_hits:
            continue

        # Pass 2c
        scopes = _build_scopes(braces, lines)
        file_len = len(lines)

        # Pass 2d + 2e: extract context and record line range
        for tag_id, line_no, enum_name in file_hits:
            scope, title_scope = _find_scope(line_no, scopes, file_len)
            _code, start, end = _extract(lines, line_no, scope)
            if title_scope:
                sig_line = lines[title_scope.sig_start - 1]
                method_name = _extract_method_name(sig_line)
                prefix = f" · {method_name}" if method_name else ""
                title = f"{fpath.name}{prefix}:{title_scope.sig_start}"
            else:
                title = f"{fpath.name}:{line_no}"
            if tag_id not in hits_by_tag:
                hits_by_tag[tag_id] = []
            hits_by_tag[tag_id].append(([line_no], fpath.name, enum_name, title, start, end))

    tracker.info(f"Found {sum(len(v) for v in hits_by_tag.values())} clean GAME_TAG refs "
                 f"across {len(hits_by_tag)} unique tags")

    # Step 5: add GAME_TAG.cs enum context as first section per tag
    game_tag_path = FULL_CS_DIR / "GAME_TAG.cs"
    if game_tag_path.exists():
        try:
            gt_lines = game_tag_path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
        except Exception as e:
            _log.error("Failed to read GAME_TAG.cs — enum context will be empty: %s", e)
            gt_lines = []
        for tag_id, name in game_tag.items():
            if tag_id not in hits_by_tag:
                continue
            pattern = f"{name} = {tag_id}"
            for idx, line in enumerate(gt_lines):
                if pattern in line:
                    ln = idx + 1
                    ctx_start = max(0, idx - 3)
                    ctx_end = min(len(gt_lines) - 1, idx + 3)
                    hits_by_tag[tag_id].insert(
                        0,
                        ([ln], "GAME_TAG.cs", name,
                         "GAME_TAG.cs — enum definition",
                         ctx_start + 1, ctx_end + 1),
                    )
                    break

    # Step 6: merge adjacent hits in same file (distance <= 2 lines)
    for tag_id in hits_by_tag:
        sections = hits_by_tag[tag_id]
        merged: list[tuple[list[int], str, str, str, int, int]] = []
        for lines_list, file, enum_name, title, start, end in sections:
            if merged:
                last = merged[-1]
                if last[1] == file and abs(last[0][-1] - lines_list[0]) <= 2:
                    # merge: combine lines, keep wider range
                    new_lines = sorted(set(last[0] + lines_list))
                    new_start = min(last[4], start)
                    new_end = max(last[5], end)
                    merged[-1] = (new_lines, file, enum_name, title, new_start, new_end)
                    continue
            merged.append((lines_list, file, enum_name, title, start, end))
        hits_by_tag[tag_id] = merged

    # Step 7: write output
    _write_toml(hits_by_tag, tracker, version_name, core_hash_value)
    tracker.summary_and_exit()
