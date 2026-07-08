"""AlphaTool 冒烟测试 —— 固定 9 张卡，每次跑独立时间戳目录，生成 HTML 审查页并打开。"""
import json, os, subprocess, sys, time, webbrowser
from datetime import datetime

GAME_DIR = r"D:\game\Hearthstone"
EXPORT_BASE = os.path.join(GAME_DIR, "export")
LOG_PATH = os.path.join(
    os.environ["USERPROFILE"],
    "AppData", "LocalLow", "Blizzard Entertainment", "Hearthstone", "Player.log",
)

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
]

BADGE_COLORS = {"NORMAL": "334155", "BGS": "8b5cf6", "HERO": "f59e0b", "BGS+HERO": "06b6d4"}


def build_json(run_dir: str):
    """写入 change_card.json，每张卡 folder 指向本次运行目录。"""
    folder_rel = os.path.relpath(run_dir, GAME_DIR).replace("\\", "/")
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
    path = os.path.join(GAME_DIR, "change_card.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False)
    return path


def wait_game():
    print("  Waiting for Hearthstone...", end="", flush=True)
    while True:
        out = subprocess.run(
            ["tasklist", "/fi", "IMAGENAME eq Hearthstone.exe", "/nh"],
            capture_output=True, text=True,
        )
        if "Hearthstone.exe" not in out.stdout:
            break
        time.sleep(3)
    print(" exited.")


def check(run_dir: str):
    """Return (pngs, errors, batch_start_clean)."""
    pngs = sorted(f for f in os.listdir(run_dir) if f.endswith(".png"))
    errors = []
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "[inject]" in line.lower() and any(
                    w in line.lower() for w in ("exception", "error", "fail")
                ):
                    errors.append(line.strip())
    ck_dir = os.path.join(GAME_DIR, "export", "checkpoints")
    batch_start = os.path.join(ck_dir, ".batch_start")
    clean_ck = not os.path.exists(batch_start) if os.path.isdir(ck_dir) else True
    return pngs, errors, clean_ck


def generate_html(run_dir: str, pngs: list[str]):
    """在 run_dir 中生成 review.html，返回路径。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cards_html = ""
    for c in CARDS:
        fname = c["outName"] + ".png"
        rendered = fname in pngs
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
<p class="sub">{now} &middot; {len(pngs)}/{len(CARDS)} rendered &middot; {os.path.basename(run_dir)}</p>
<div class="grid">{cards_html}</div>
</body></html>"""
    path = os.path.join(run_dir, "review.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(EXPORT_BASE, f"smoke_test_{ts}")
    os.makedirs(run_dir)

    print("=== AlphaTool Smoke Test ===")
    print(f"  Run dir: {run_dir}")
    print(f"  9 cards, 4 mode combinations, 3 crash survivors\n")

    # 1. Write test JSON
    json_path = build_json(run_dir)
    print(f"[1/4] Test JSON: {json_path}")

    # 2. Launch game
    print("[2/4] Launching Hearthstone...")
    subprocess.Popen(
        [os.path.join(GAME_DIR, "Hearthstone.exe"),
         "-offline", "-launch", "-autoexport", "-export-delay", "2"],
        cwd=GAME_DIR,
    )
    wait_game()

    # 3. Check
    print("[3/4] Checking results...")
    pngs, errors, ck_clean = check(run_dir)
    print(f"      PNGs: {len(pngs)}/{len(CARDS)}")
    print(f"      Errors in log: {len(errors)}")
    print(f"      .batch_start cleaned: {ck_clean}")
    for e in errors:
        print(f"        {e[:120]}")

    # 4. Generate HTML + open
    print("[4/4] Generating review page...")
    html_path = generate_html(run_dir, pngs)
    webbrowser.open(html_path)
    print(f"      Opened: {html_path}")

    ok = len(pngs) == len(CARDS) and len(errors) == 0 and ck_clean
    print(f"\n{'PASS' if ok else 'FAIL'} — {len(pngs)}/{len(CARDS)} PNGs, {len(errors)} errors, batch_start={'clean' if ck_clean else 'LEAKED'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
