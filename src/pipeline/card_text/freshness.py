"""Port freshness — card_text 端口新鲜度的共享校验。

不变量：卡图导出（管线步与 regen）烙入的文本 = 已确认端口的输出。
三条校验（任一不过即拒绝）：
  1. card_text_cs 与 full_cs 无未确认差异（C# builder 层自上次移植确认后未变）；
  2. card_text 表有当前版本的行（文本已渲染，而非缺省）；
  3. （仅跳过路径）state.toml 的 text_revision 与当前 card_text zhCN export 指纹一致。

card_text 管线用本模块做覆盖率门禁与基线前滚；card_image / regen 用它做导出前置。
"""

from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

import tomli_w

from src.infra.paths import paths

_GIT_TIMEOUT = 30
LEGAL_STATUSES = {"ported", "fallback", "unsupported"}
PENDING_MANIFEST = "pending_changes.toml"


def cs_repo() -> Path:
    return paths.root() / "artifacts" / "card_text_cs"


def coverage_path() -> Path:
    return paths.root() / "config" / "builder_coverage.toml"


# ── CS 刷新与差异 ───────────────────────────────────────────────────────────────

def refresh_cs(tracker=None) -> list[str]:
    """Refresh card_text_cs from full_cs: clean noise → copy → write version.

    Mirrors the proven step_decompile_check semantics: git_clean discards manual
    noise so the diff only reflects the fresh copy from full_cs.
    """
    import re
    import shutil

    from ._git import CARDTEXT_CS, git_clean

    full_cs = paths.root() / "artifacts" / "full_cs"
    factory = full_cs / "CardTextBuilderFactory.cs"
    if not factory.exists():
        return []

    factory_text = factory.read_text(encoding="utf-8", errors="replace")
    builder_classes = sorted(set(re.findall(r"new\s+(\w+)", factory_text)))

    CARDTEXT_CS.mkdir(parents=True, exist_ok=True)
    git_clean(tracker)

    files_to_copy = ["CardTextBuilderFactory.cs", "CardTextBuilder.cs"]
    files_to_copy.extend(f"{name}.cs" for name in builder_classes)

    copied = []
    for filename in files_to_copy:
        src = full_cs / filename
        if src.exists():
            shutil.copy2(str(src), str(CARDTEXT_CS / filename))
            copied.append(filename)
    return copied


def write_version_file(version_name: str, core_hash: str) -> None:
    from ._git import CARDTEXT_CS
    (CARDTEXT_CS / "version").write_text(
        f"version_name: {version_name}\ncore_hash: {core_hash}\n",
        encoding="utf-8",
    )


def ensure_baseline(version_name: str, tracker=None) -> None:
    """First run: initialize card_text_cs git repo and commit the initial baseline."""
    from ._git import CARDTEXT_CS, git_init
    if (CARDTEXT_CS / ".git").exists():
        return
    git_init(tracker)
    for args in (["add", "-A"], ["commit", "-m", f"baseline: {version_name}"]):
        subprocess.run(["git", *args], cwd=str(CARDTEXT_CS),
                       capture_output=True, timeout=_GIT_TIMEOUT)


def pending_changes() -> tuple[bool, list[str]]:
    """Diff card_text_cs working copy vs baseline HEAD.

    Returns (has_pending, changed_files) — tracked .cs modifications plus
    untracked .cs files ('version' marker excluded, as in git_check).
    """
    repo = cs_repo()
    if not (repo / ".git").exists():
        return True, ["(card_text_cs 基线仓库不存在)"]

    def _git(*args: str) -> str:
        r = subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=_GIT_TIMEOUT)
        return r.stdout

    modified = [f for f in _git("diff", "--name-only", "HEAD").strip().split("\n")
                if f and f.endswith(".cs")]
    untracked = [f for f in _git("ls-files", "--others", "--exclude-standard").strip().split("\n")
                 if f.endswith(".cs")]
    changed = sorted(set(modified) | set(untracked))
    return bool(changed), changed


def count_source_files(stat_output: str) -> int:
    """Count file-entry lines in a `git status --short` / `diff --name-only` style output.

    Non-empty lines count as file entries (pure, tested).
    """
    return sum(1 for line in stat_output.splitlines() if line.strip())


# ── 覆盖率注册表 ────────────────────────────────────────────────────────────────

def load_coverage() -> dict:
    """Load builder_coverage.toml. Raises on malformed status values."""
    path = coverage_path()
    with open(path, "rb") as f:
        data = tomllib.load(f)
    builders = data.get("builders", {})
    for type_id, entry in builders.items():
        status = entry.get("status") if isinstance(entry, dict) else entry
        if status not in LEGAL_STATUSES:
            raise ValueError(
                f"builder_coverage.toml: type {type_id} 非法 status `{status}`"
                f"（合法值 {sorted(LEGAL_STATUSES)}）")
    return data


def coverage_confirmed_for(data: dict, version_name: str, core_hash: str) -> bool:
    """True when the registry's人工确认位 matches the current game version."""
    meta = data.get("metadata", {})
    return (meta.get("ported_for_version") == version_name
            and meta.get("ported_core_hash") == core_hash)


# ── pending 清单与基线前滚 ─────────────────────────────────────────────────────

def write_pending_manifest(version_name: str, core_hash: str, changed_files: list[str],
                           coverage: dict | None = None) -> Path:
    """落盘机器可读的欠账锚点：artifacts/card_text_cs/pending_changes.toml。

    todo 卡片引用它、任务包工具读它；移植确认（coverage 更新）后下一次管线运行
    会前滚基线，此清单随之失效删除。
    """
    dest = cs_repo() / PENDING_MANIFEST
    meta = (coverage or {}).get("metadata", {})
    data = {
        "version_name": version_name,
        "core_hash": core_hash,
        "changed_files": changed_files,
        "ported_for_version": meta.get("ported_for_version", ""),
        "note": "C# builder 变更未移植确认；card_text/card_image 均已 fail-closed。"
                "人工移植后更新 config/builder_coverage.toml 的 ported_for_version。",
    }
    tmp = dest.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        tomli_w.dump(data, f)
    tmp.replace(dest)
    return dest


def advance_baseline(version_name: str, core_hash: str) -> bool:
    """Port confirmed — commit card_text_cs working copy as the new baseline.

    The baseline only ever advances on human port confirmation, never on mere
    observation: this is what prevents 'baseline drifted → next diff empty →
    stale renderer silently renders new data'.
    """
    repo = cs_repo()
    for args in (["add", "-A"], ["commit", "-m", f"port-confirmed: {version_name} {core_hash}"]):
        r = subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=_GIT_TIMEOUT)
        if r.returncode != 0 and args[0] != "commit":
            return False
    manifest = repo / PENDING_MANIFEST
    if manifest.exists():
        manifest.unlink()
    return True


# ── PG 侧行存在性与文本指纹 ────────────────────────────────────────────────────

def card_text_row_count(conn, version_id: int) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM card_text WHERE version_id = %s", (version_id,))
        return cur.fetchone()[0]


def text_revision(conn, version_id: int) -> str | None:
    """Fingerprint of the zhCN export column (the exact text baked into images).

    Other-locale-only changes do not affect images and do not change the revision.
    """
    with conn.cursor() as cur:
        cur.execute("""
            SELECT md5(string_agg(dbf_id::text || ':' || (export_text ->> 'zhCN'), '|' ORDER BY dbf_id))
            FROM card_text WHERE version_id = %s
        """, (version_id,))
        row = cur.fetchone()
        return row[0] if row else None
