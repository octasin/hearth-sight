"""oracle 参照输出 vs Python port diff 报告。

三分类（定性见 NOTES.md）：
  一致     — port 忠实于 C# 静态语义
  已裁决   — 刻意简化带理由（规则库 ADJUDICATED）
  待裁决   — 双方都解释不了的差异，需人看

用法: uv run scripts/compare_oracle.py（需先跑 export + tools/bin/card_text_oracle/oracle.exe）
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # 仓库根

from src.infra.paths import paths  # noqa: E402

OUT_DIR = paths.root() / "artifacts" / "card_text_oracle"

from src.pipeline.card_text.renderer import build_text  # noqa: E402
from src.infra.locale_text import LOCALES  # noqa: E402


# real/ 完整性基线（2026-08-22 首建 23 文件）：子集语义下"在场文件"哈希全对也
# 防不住**被删**——预期清单缺失即报；新增/移除支撑源时本清单同步更新
EXPECTED_REAL = {
    "CardTextHistoryData.cs", "DbfLocValue.cs", "GAME_TAG.cs",
    "GameStringTable.cs", "GameStrings.cs", "Global.cs",
    "ReadOnlySpanExtensions.cs", "ReadOnlySpanStreamReader.cs",
    "RewardItem.cs", "TAG_CARDTYPE.cs", "TAG_CARD_SET.cs", "TAG_CLASS.cs",
    "TAG_ENCHANTMENT_VISUAL.cs", "TAG_LETTUCE_FACTION.cs", "TAG_PREMIUM.cs",
    "TAG_RACE.cs", "TAG_RARITY.cs", "TAG_ROLE.cs", "TAG_SPELL_SCHOOL.cs",
    "TAG_ZONE.cs", "TagDelta.cs", "TextUtils.cs", "TipCategory.cs",
}


def check_source_sync(root: Path | None = None) -> list[str]:
    """oracle 源同步对账（机械保证）：tools/card_text_oracle/src 与反编译基线逐文件
    哈希一致 + 基线版本与导出数据版本一致。失配返回错误列表（空=通过）——旧源审计
    = 假安心，main() 据此拒出报告。"""
    import hashlib

    root = root or paths.root()
    def sha(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    problems: list[str] = []
    real_dir = root / "tools/card_text_oracle/src/real"
    present = {p.name for p in real_dir.glob("*.cs")}
    if missing := (EXPECTED_REAL - present):
        problems.append(f"src/real 预期文件缺失 {sorted(missing)}——支撑源被删将致编译"
                        "失败或行为漂移，缺失即拒（新增源请更新 EXPECTED_REAL）")
    src_b = root / "tools/card_text_oracle/src/builders"
    ref_b = root / "artifacts/card_text_cs"
    src_map = {p.name: sha(p) for p in src_b.glob("*.cs")}
    ref_map = {p.name: sha(p) for p in ref_b.glob("*.cs")}
    if src_map != ref_map:
        missing = sorted(set(ref_map) - set(src_map))
        extra = sorted(set(src_map) - set(ref_map))
        changed = sorted(n for n in set(src_map) & set(ref_map) if src_map[n] != ref_map[n])
        problems.append(
            f"src/builders 与 card_text_cs 不同步（缺 {missing} / 多 {extra} / 改 {changed}）"
            "——同步拷贝 *.cs 后 uv run python tools/build.py 重编")
    # real/ 是 full_cs 的选取子集；full_cs 有子目录（如 Assets/Global.cs），按文件名
    # 建全树索引对账，同名多份且内容互异视为歧义（哈希与任一候选全等才放行）
    full_cs = root / "artifacts/full_cs"
    index: dict[str, list[Path]] = {}
    for p in full_cs.rglob("*.cs"):
        index.setdefault(p.name, []).append(p)
    for p in sorted((root / "tools/card_text_oracle/src/real").glob("*.cs")):
        cands = index.get(p.name, [])
        hashes = {sha(c) for c in cands}
        if not cands:
            problems.append(f"src/real/{p.name} 在 full_cs 已不存在（反编译基线变动，需重选支撑源）")
        elif len(cands) > 1 and len(hashes) > 1:
            problems.append(
                f"src/real/{p.name} 在 full_cs 同名多份且内容互异"
                f"（{[str(c.relative_to(full_cs)) for c in cands]}），需人工指定")
        elif sha(p) not in hashes:
            problems.append(f"src/real/{p.name} 与 full_cs 哈希不一致（full_cs 刷新未同步）")
    return problems

# ── 已裁决规则库（种子清单 + 2026-08-21 用户裁决）──────────────────────────────
# matcher(oracle, port, ctx) -> True 表示该差异可由本规则解释

def _strip_x(s):
    return s.replace("[x]", "")


def adj_x_marker(oracle, port, ctx):
    """[x] 布局标记：C# builder 路径保留，port common_pipeline 剥离（显示层清理，已裁决）。
    清理点谜底（2026-08-21 本实验期间破案）：UberText 标记引擎（Blizzard.T5.UberText.
    Runtime.dll → UberText.cs:2982 IsValidSquareBracketTag）按**单字符**解析方括号标签，
    词表 = [b]/[d]/[x] 三个——全游戏 125 程序集不存在 "[x]" 字符串字面量，历次字面量
    检索必然落空。Assembly-CSharp 仅 3 处 Replace("[x]","")（引用型组装路径）。
    衍生发现：port 只剥 [x]，[b]（thTH 19,231/deDE/jaJP 原文）与 [d]（deDE 873/ruRU）
    存活至 export_text 并烙入卡图——zhCN/enUS 近零，落在「其他 locale 未投入」域内。"""
    return _strip_x(oracle) == port


def adj_type31(oracle, port, ctx):
    """31 六槽：服务端替换真种族名 → 泛称正确；@ 仅 count≠0 替换 vs port 无条件。"""
    return ctx["type"] == 31


def adj_type9(oracle, port, ctx):
    """9 decorate：C# 无 EntityDef override（静态=raw {0}/{1}），port 模拟 Entity 路径。"""
    return ctx["type"] == 9


def adj_type47(oracle, port, ctx):
    """47 UNIVERSAL：port 无实现回退 default（builder_coverage unsupported），oracle 为真 DSL。"""
    return ctx["type"] == 47


def adj_lang_rules(oracle, port, ctx):
    """语言规则取首项（已裁决，用户 2026-08-21：当时最省力方案，主战场 zhCN/enUS，
    其他 locale 未投入）。实测分布：frFR 3652 / itIT 1948 / koKR 905 / ruRU 393 /
    plPL 290 / **enUS 171** / esES 164 / esMX 144 / deDE 141 / ptBR 138（zhCN/zhTW 0）。
    注意 enUS 171 条落在主战场内（"Awaken in 2 turn"）；C# 参考实现已反编译在仓
    （GameStrings.cs GetPluralIndex:2408 起，locale switch + 前后文取数，~百行可移植，
    oracle 可验证）——reopen 条件：决定投入 enUS 复数正确性时。"""
    raw = ctx["raw"]
    return "|4(" in raw or "|1(" in raw


def adj_placeholder_brackets(oracle, port, ctx):
    """占位符「」框（已裁决，用户 2026-08-21）：游戏真值无框（zhCN=某张牌
    enUS=another card），port 刻意加框让替换效果显式可见——裸的「释放某张牌」
    读感差。前身 {某张牌} 因 AlphaTool 花括号转义负担改「」（brace_escape 即其遗迹）。"""
    return port.replace("「", "").replace("」", "") == oracle


def adj_type18(oracle, port, ctx):
    """18 HIDDEN_CHOICE：C# 静态留 {0}，port 模拟 Entity 路径替换 unknown。"""
    return ctx["type"] == 18


def adj_type43(oracle, port, ctx):
    """43 HERALD（已裁决，用户 2026-08-21）：port 恒用 GAMEPLAY_HERALD_DEFAULT，
    oracle 按职业给类名（Onyxia/Ragnaros/…）——刻意简化。"""
    return ctx["type"] == 43


def adj_keyword_generic(oracle, port, ctx):
    """41 DYNAMIC_KEYWORD（已裁决，用户 2026-08-21）+ 36 BATTLEGROUNDS_ZILLIAX（已裁决，
    用户 2026-08-21）：port 用泛称「额外效果」，oracle 给静态可定的真名。
    41 两卡均 CATACOLYSM 可收藏扩展卡、非酒馆（set_registry 1980 + 无 TECH_LEVEL）；
    36 仅存金版 BG29_100_G（普通版不在 v322 数据，战棋已移除——用户印象+查询证实），
    moot，泛称保留。"""
    return ctx["type"] in (41, 36)


def adj_type32(oracle, port, ctx):
    """32 BG_QUEST（已裁决，用户 2026-08-21）：C# 无 EntityDef override（静态=raw 留 {0}），
    port 填 tag 535 任务进度——数字静态可知，BG 任务恒以实体形态出现，Entity 模拟正确。"""
    return ctx["type"] == 32


def adj_type24_hidden(oracle, port, ctx):
    """24 HIDDEN_ENTITY（已裁决，用户 2026-08-21）：@ 后为"只有你能看得到"的秘密段，
    静态卡查应隐藏——port 截断 @ 前缀正确。"""
    return ctx["type"] == 24


def adj_type13_bug(oracle, port, ctx):
    """13 GAMEPLAY_STRING（已裁决，用户 2026-08-21）：**port bug 确认**——C# 截断 @ 后文
    再替换（一份升级条件），port 不截断致条件重复两遍。分类为已确认缺陷待修，非刻意简化。"""
    return ctx["type"] == 13


def adj_data_bug_spaced_rule(oracle, port, ctx):
    """B deDE 空格 |4 (（已裁决，用户 2026-08-22）：**数据侧设计师 bug 原样露出**——
    deDE 写作 "|4 (Zug, Zügen)"（带空格），C# 解析器空格容忍静默处理，port 正则不吃、
    规则字面存活。刻意保留：要有看到设计失误的能力，不静默擦屁股。"""
    return "|4 (" in ctx["raw"] or "|1 (" in ctx["raw"]


def adj_data_bug_marker_brace(oracle, port, ctx):
    """C 标记-花括线（已裁决，用户 2026-08-22）：数据侧格式手误（${0}、#{1…} 残缺）
    原样保留——C# 吞标记+花括线产 0} 噪声同样是擦屁股，port 保留字面。"""
    return bool(re.search(r"[#$@][{]", ctx["raw"]))


def adj_marker_prefix_word(oracle, port, ctx):
    """D3 jaJP 标记前置词（已裁决，用户 2026-08-22）：$合計5 型——标记后跟内容字，
    C# 无数字兜底会连内容字一起吞（$合→吞，产 計5），port 保留 $合計5 原样。"""
    return bool(re.search(r"[#$](?![ad]?\d)", ctx["raw"]))


def adj_entity_sim_generic(oracle, port, ctx):
    """D2 Entity-sim 填占位·泛化（已裁决，用户 2026-08-22 有意为之）：C# 静态路径
    留 {N}（无 EntityDef override 或静态不填），port 填占位符模拟 Entity 显示语义——
    兜底规则，覆盖未被逐 type 注册的同族残余（15/20/19/12 等）。"""
    return bool(re.search(r"\{\d\}", oracle)) and "「" in port


ADJUDICATED = [
    ("x-marker", adj_x_marker),
    ("type31-race-generic", adj_type31),
    ("type9-entity-sim", adj_type9),
    ("type47-fallback", adj_type47),
    ("lang-rules-take-first", adj_lang_rules),
    ("placeholder-brackets", adj_placeholder_brackets),
    ("type18-entity-sim", adj_type18),
    ("type43-herald-default", adj_type43),
    ("keyword-generic-41-36", adj_keyword_generic),
    ("type32-entity-sim", adj_type32),
    ("type24-hidden-segment", adj_type24_hidden),
    ("type13-bug-confirmed", adj_type13_bug),
    ("data-bug-spaced-rule", adj_data_bug_spaced_rule),
    ("data-bug-marker-brace", adj_data_bug_marker_brace),
    ("marker-prefix-word-kept", adj_marker_prefix_word),
    ("entity-sim-fill-generic", adj_entity_sim_generic),
]


def signature(oracle, port):
    """diff 签名：数字归一 + 引号归一，用于聚类相似差异。"""
    a = re.sub(r"\d+", "N", oracle)
    b = re.sub(r"\d+", "N", port)
    a = a.replace('"', "Q").replace("\n", " ")
    b = b.replace('"', "Q").replace("\n", " ")
    # 取首个差异片段
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            return f"oracle[{a[max(0,i-8):i+16]}] vs port[{b[max(0,i-8):i+16]}]"
    return f"len oracle={len(a)} port={len(b)} tail[{a[len(b):len(b)+24] if len(a)>len(b) else b[len(a):len(a)+24]}]"


def main():
    problems = check_source_sync()
    if problems:
        for p in problems:
            print(f"[sync-gate] {p}")
        raise SystemExit("oracle 源同步门禁未过——报告作废先同步（见上）")
    inp = json.loads((OUT_DIR / "oracle_input.json").read_text(encoding="utf-8"))
    # 基线版本与导出数据版本对账（card_text_cs/version 是 freshness 基线锚）
    ver_file = paths.root() / "artifacts/card_text_cs/version"
    if ver_file.exists():
        for line in ver_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("version_name:"):
                baseline = line.split(":", 1)[1].strip()
                if inp.get("version_name") and baseline != inp["version_name"]:
                    raise SystemExit(
                        f"[sync-gate] 基线 {baseline} ≠ 导出数据 {inp['version_name']}"
                        "——源与数据版本错配，报告作废，先重跑 export（或同步重编 oracle）")
                break
    out = json.loads((OUT_DIR / "oracle_output.json").read_text(encoding="utf-8"))

    targets = {t["dbfId"]: t for t in inp["targets"]}
    cards = inp["cards"]

    stats = defaultdict(lambda: {"total": 0, "same": 0, "adj": defaultdict(int), "open": 0})
    open_examples = defaultdict(list)   # (type, signature) -> [(dbf, loc, oracle, port)]
    adj_examples = defaultdict(list)
    port_errors = 0

    for r in out["results"]:
        dbf, loc, t, oracle = r["dbfId"], r["locale"], r["type"], r["result"]
        st = stats[t]
        st["total"] += 1

        card = cards[str(dbf)]
        card_data = {
            "CARD": {
                "m_ID": dbf,
                "m_textInHand": card["textInHand"],
                "m_cardTextBuilderType": t,
                "m_noteMiniGuid": targets[dbf]["noteMiniGuid"],
            },
            "tags": targets[dbf]["tags"],
        }
        try:
            port = build_text(card_data, loc)
        except Exception as ex:
            port_errors += 1
            port = f"!PORT-EX:{type(ex).__name__}"

        if oracle.startswith("!EX:"):
            # oracle 侧异常也是待裁决（stub 面缺口）
            if len(open_examples[(t, oracle[:60])]) < 2:
                open_examples[(t, oracle[:60])].append((dbf, loc, oracle, port))
            st["open"] += 1
            continue

        if port == oracle:
            st["same"] += 1
            continue

        ctx = {"type": t, "locale": loc, "dbf": dbf,
               "raw": card["textInHand"].get(loc, "") or ""}
        for name, matcher in ADJUDICATED:
            if matcher(oracle, port, ctx):
                st["adj"][name] += 1
                if len(adj_examples[name]) < 3:
                    adj_examples[name].append((dbf, loc, oracle, port))
                break
        else:
            sig = signature(oracle, port)
            st["open"] += 1
            if len(open_examples[(t, sig)]) < 2:
                open_examples[(t, sig)].append((dbf, loc, oracle, port))

    # ── 报告 ──
    lines = []
    lines.append(f"# oracle diff 报告 — {out['version_name']}（{sum(s['total'] for s in stats.values())} 对比）\n")
    lines.append(f"port 侧异常: {port_errors}\n")
    lines.append("\n## 按 builder type 汇总\n")
    lines.append("| type | 总数 | 一致 | 已裁决 | 待裁决 | 已裁决明细 |")
    lines.append("|---|---|---|---|---|---|")
    for t in sorted(stats):
        s = stats[t]
        adj_total = sum(s["adj"].values())
        detail = " ".join(f"{k}={v}" for k, v in sorted(s["adj"].items()))
        lines.append(f"| {t} | {s['total']} | {s['same']} | {adj_total} | {s['open']} | {detail} |")

    lines.append("\n## 已裁决差异（示例）\n")
    for name in sorted(adj_examples):
        lines.append(f"### {name}")
        for dbf, loc, oracle, port in adj_examples[name]:
            lines.append(f"- dbf={dbf} {loc}")
            lines.append(f"  - oracle: {oracle[:160]!r}")
            lines.append(f"  - port:   {port[:160]!r}")

    lines.append("\n## 待裁决差异（按签名聚类）\n")
    for (t, sig), exs in sorted(open_examples.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        lines.append(f"### type={t} — {sig}")
        for dbf, loc, oracle, port in exs:
            lines.append(f"- dbf={dbf} {loc}")
            lines.append(f"  - oracle: {oracle[:200]!r}")
            lines.append(f"  - port:   {port[:200]!r}")

    report = "\n".join(lines)
    dest = OUT_DIR / "diff_report.md"
    dest.write_text(report, encoding="utf-8")
    print(report[:3000])
    print(f"\n... full report -> {dest}")
    total_open = sum(s["open"] for s in stats.values())
    print(f"\nSUMMARY: 待裁决 {total_open} / {sum(s['total'] for s in stats.values())}")


if __name__ == "__main__":
    main()
