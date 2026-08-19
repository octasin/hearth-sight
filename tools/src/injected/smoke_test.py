"""AlphaTool smoke test — fixed cards, timestamped output dir, auto-open HTML review.

Game directory resolution (priority order):
  1. --game-dir CLI argument
  2. HEARTHSTONE_DIR environment variable
  3. Default: D:/game/Hearthstone (prints warning if missing)
"""
import argparse
import json
import os
import subprocess
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
LOG_PATH = Path(os.environ["USERPROFILE"]) / "AppData" / "LocalLow" / "Blizzard Entertainment" / "Hearthstone" / "Player.log"


def get_game_dir(args_game_dir: str | None) -> Path:
    """Resolve game directory from args, env, or default."""
    if args_game_dir:
        return Path(args_game_dir)
    env_dir = os.environ.get("HEARTHSTONE_DIR")
    if env_dir:
        return Path(env_dir)
    default = Path(r"D:\game\Hearthstone")
    if default.exists():
        return default
    print("FAILED: Game directory not found.")
    print("  Specify with --game-dir <path> or set HEARTHSTONE_DIR environment variable.")
    print(f"  Default {default} does not exist.")
    sys.exit(1)

CARDS = [
    # BG minion (tech>0) — NORMAL + BGS
    {"cardID": "BG31_361", "premium": "NORMAL", "outName": "01_BG_minion_NORMAL",
     "label": "BG31_361 — Bellowing Tyrant", "mode": "NORMAL", "desc": "Tavern minion baseline"},
    {"cardID": "BG31_361", "premium": "NORMAL", "useBattlegroundsStyle": True, "outName": "02_BG_minion_BGS",
     "label": "BG31_361 — Bellowing Tyrant", "mode": "BGS", "desc": "Tavern minion battlegrounds"},
    # BG hero — NORMAL / BGS / HERO / BGS+HERO
    {"cardID": "BG20_HERO_242", "premium": "NORMAL", "outName": "03_BG_hero_NORMAL",
     "label": "BG20_HERO_242 — Guff Runetotem", "mode": "NORMAL", "desc": "BG hero baseline"},
    {"cardID": "BG20_HERO_242", "premium": "NORMAL", "useBattlegroundsStyle": True, "outName": "04_BG_hero_BGS",
     "label": "BG20_HERO_242 — Guff Runetotem", "mode": "BGS", "desc": "BG hero battlegrounds"},
    {"cardID": "BG20_HERO_242", "premium": "NORMAL", "useHeroStyle": True, "outName": "05_BG_hero_HERO",
     "label": "BG20_HERO_242 — Guff Runetotem", "mode": "HERO", "desc": "BG hero full body"},
    {"cardID": "BG20_HERO_242", "premium": "NORMAL", "useBattlegroundsStyle": True, "useHeroStyle": True,
     "outName": "06_BG_hero_BGS_HERO", "label": "BG20_HERO_242 — Guff Runetotem",
     "mode": "BGS+HERO", "desc": "BG hero combined"},
    # Crash survivors — 之前导致 Unity 原生层 0x80000003 崩溃
    {"cardID": "HERO_02at_Nerzhul_hl", "premium": "NORMAL", "useHeroStyle": True,
     "outName": "07_crash_Nerzhul", "label": "HERO_02at_Nerzhul_hl — Ner'zhul",
     "mode": "HERO", "desc": "crash survivor (corrupted CAB)", "crash_survivor": True},
    {"cardID": "HERO_04ay", "premium": "NORMAL", "useHeroStyle": True,
     "outName": "08_crash_HERO_04ay", "label": "HERO_04ay",
     "mode": "HERO", "desc": "crash survivor", "crash_survivor": True},
    {"cardID": "HERO_11aj", "premium": "NORMAL", "useHeroStyle": True,
     "outName": "09_crash_HERO_11aj", "label": "HERO_11aj",
     "mode": "HERO", "desc": "crash survivor (corrupted CAB)", "crash_survivor": True},
    # Asset resolver failures — 游戏 AssetBundlesAliasedAssetResolver 找不到 cardID
    # (Core Set alias 映射缺失 / Duels 退役后资产裁剪)，2026-07-09 全量导出时发现
    {"cardID": "PVPDR_Hero_Kulzon", "premium": "NORMAL",
     "outName": "10_resolve_Kulzon", "label": "PVPDR_Hero_Kulzon — 施法大师库尔佐",
     "mode": "NORMAL", "desc": "Duels hero (retired), asset possibly pruned"},
    {"cardID": "PVPDR_Hero_Kulzon", "premium": "NORMAL", "useHeroStyle": True,
     "outName": "11_resolve_Kulzon_hero", "label": "PVPDR_Hero_Kulzon — 施法大师库尔佐",
     "mode": "HERO", "desc": "Duels hero (retired), asset possibly pruned"},
    {"cardID": "CORE_CS2_073", "premium": "NORMAL",
     "outName": "12_resolve_ColdBlood", "label": "CORE_CS2_073 — 冷血",
     "mode": "NORMAL", "desc": "Core set alias, asset resolver can't find"},
    {"cardID": "CORE_EX1_316", "premium": "NORMAL",
     "outName": "13_resolve_PowerOverwhelming", "label": "CORE_EX1_316 — 力量的代价",
     "mode": "NORMAL", "desc": "Core set alias, asset resolver can't find"},
    {"cardID": "CORE_VAN_EX1_563", "premium": "NORMAL",
     "outName": "14_resolve_Malygos", "label": "CORE_VAN_EX1_563 — 玛里苟斯",
     "mode": "NORMAL", "desc": "Core set alias, asset resolver can't find"},
]

BADGE_COLORS = {"NORMAL": "334155", "BGS": "8b5cf6", "HERO": "f59e0b", "BGS+HERO": "06b6d4"}


def build_json(run_dir: Path, game_dir: Path) -> Path:
    """Write change_card.json, each card's folder points to the run directory."""
    folder_rel = os.path.relpath(str(run_dir), str(game_dir)).replace("\\", "/")
    entries = []
    for c in CARDS:
        entry = {
            "cardID": c["cardID"], "premium": c["premium"], "noChange": True,
            "width": 512, "height": 707, "folder": folder_rel, "outName": c["outName"],
        }
        wait = 0.5 if any(k in c for k in ("useBattlegroundsStyle", "useHeroStyle")) else 0.3
        entry["waitTime"] = wait
        if c.get("useBattlegroundsStyle"):
            entry["useBattlegroundsStyle"] = True
        if c.get("useHeroStyle"):
            entry["useHeroStyle"] = True
        entries.append(entry)
    path = game_dir / "change_card.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False)
    return path


def wait_game(timeout: float = 300.0):
    """Wait for Hearthstone.exe to exit, with timeout + force kill."""
    print(f"  Waiting for Hearthstone... (timeout={timeout:.0f}s)", end="", flush=True)
    start = time.monotonic()
    while True:
        out = subprocess.run(
            ["tasklist", "/fi", "IMAGENAME eq Hearthstone.exe", "/nh"],
            capture_output=True, text=True,
        )
        if "Hearthstone.exe" not in out.stdout:
            print(" exited.")
            return
        elapsed = time.monotonic() - start
        if elapsed > timeout:
            print(f"\n  TIMEOUT after {elapsed:.0f}s — force killing Hearthstone.exe...")
            subprocess.run(["taskkill", "/f", "/im", "Hearthstone.exe"],
                           capture_output=True)
            print("  killed.")
            return
        time.sleep(3)


def check(run_dir: Path, game_dir: Path):
    """Return (webps, errors, batch_start_clean)."""
    webps = sorted(f for f in run_dir.iterdir() if f.suffix == ".webp")
    webp_names = [p.name for p in webps]
    errors = []
    if LOG_PATH.exists():
        with open(LOG_PATH, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "[inject]" in line.lower() and any(
                    w in line.lower() for w in ("exception", "error", "fail")
                ):
                    errors.append(line.strip())
    ck_dir = game_dir / "export" / "checkpoints"
    batch_start = ck_dir / ".batch_start"
    clean_ck = not batch_start.exists() if ck_dir.is_dir() else True
    return webp_names, errors, clean_ck


def generate_html(run_dir: Path, webps: list[str]):
    """Generate review.html in run_dir, return path."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cards_html = ""
    for c in CARDS:
        fname = c["outName"] + ".webp"
        rendered = fname in webps
        cls = "pass" if rendered else "fail"
        badges = ""
        for m in c["mode"].split("+"):
            color = BADGE_COLORS.get(m, "888")
            badges += f'<span class="badge" style="background:#{color}">{m}</span> '
        if c.get("crash_survivor"):
            badges += '<span class="badge crash">CRASH SURVIVOR</span> '
        if not rendered:
            badges += '<span class="badge fail">MISSING</span> '
        img_html = (
            f'<img src="{fname}" alt="{c["label"]}">' if rendered
            else f'<div class="missing">{fname} not found</div>'
        )
        cards_html += f"""
<div class="card {cls}">
  {img_html}
  <div class="info">
    <div class="label">{c['label']}</div>
    <div class="meta">{badges}{c['desc']}</div>
  </div>
</div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>Smoke Test — {now}</title>
<style>
  body {{ background:#1a1a2e; color:#e0e0e0; font:14px/1.5 system-ui,sans-serif; margin:0; padding:20px; }}
  h1 {{ color:#00d4ff; font-size:22px; margin-bottom:6px; }}
  .sub {{ color:#888; font-size:13px; margin-bottom:24px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:20px; }}
  .card {{ background:#16213e; border-radius:10px; padding:16px; border:1px solid #2a3a5e; }}
  .card.pass {{ border-color:#2ecc71; }}
  .card.fail {{ border-color:#ef4444; }}
  .card img {{ width:100%; height:auto; border-radius:6px; background:#0d1117; }}
  .missing {{ color:#ef4444; padding:40px; text-align:center; font-size:16px; }}
  .info {{ margin-top:10px; }}
  .label {{ font-weight:600; font-size:15px; }}
  .meta {{ color:#888; font-size:12px; margin-top:4px; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:4px; font-size:11px; font-weight:600; margin-right:4px; color:#fff; }}
  .badge.crash {{ background:#ef4444; }}
  .badge.fail {{ background:#ef4444; }}
</style></head>
<body>
<h1>AlphaTool Smoke Test</h1>
<p class="sub">{now} &middot; {len(webps)}/{len(CARDS)} rendered &middot; {run_dir.name}</p>
<div class="grid">{cards_html}</div>
</body></html>"""
    path = run_dir / "review.html"
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return str(path)


def main():
    parser = argparse.ArgumentParser(
        description="AlphaTool smoke test — launch game, render cards, open review HTML")
    parser.add_argument("--game-dir", metavar="PATH",
                        help="Game root directory (or set HEARTHSTONE_DIR env var)")
    args = parser.parse_args()

    game_dir = get_game_dir(args.game_dir)
    export_base = game_dir / "export"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = export_base / f"smoke_test_{ts}"
    run_dir.mkdir(parents=True)

    print("=== AlphaTool Smoke Test ===")
    print(f"  Run dir: {run_dir}")
    print(f"  {len(CARDS)} cards, multiple mode combinations, 3 crash survivors, 4 asset-resolve failures\n")

    # 1. Write test JSON
    json_path = build_json(run_dir, game_dir)
    print(f"[1/4] Test JSON: {json_path}")

    # 2. Launch game
    print("[2/4] Launching Hearthstone...")
    subprocess.Popen(
        [str(game_dir / "Hearthstone.exe"),
         "-offline", "-launch", "-autoexport", "-export-delay", "2"],
        cwd=str(game_dir),
    )
    wait_game()

    # 3. Check
    print("[3/4] Checking results...")
    webps, errors, ck_clean = check(run_dir, game_dir)
    print(f"      WebPs: {len(webps)}/{len(CARDS)}")
    print(f"      Errors in log: {len(errors)}")
    print(f"      .batch_start cleaned: {ck_clean}")
    for e in errors:
        print(f"        {e[:120]}")

    # 4. Generate HTML + open
    print("[4/4] Generating review page...")
    html_path = generate_html(run_dir, webps)
    webbrowser.open(html_path)
    print(f"      Opened: {html_path}")

    ok = len(webps) == len(CARDS) and len(errors) == 0 and ck_clean
    print(f"\n{'PASS' if ok else 'FAIL'} — {len(webps)}/{len(CARDS)} WebPs, {len(errors)} errors, batch_start={'clean' if ck_clean else 'LEAKED'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
