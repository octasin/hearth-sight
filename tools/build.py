"""tools 统一构建：dotnet build 全部工程 → 按部署单元拷贝 bin/<单元>/ → 写 bin/MANIFEST.toml。

解决"exe 无出处问题"：bin/ 不进 git，MANIFEST 记录源码 commit / 是否脏树 / SDK /
时间，使任何 bin 产物可追溯。脏工作区不拒绝构建（单人仓轻量），但 MANIFEST 标
dirty = true——盖章的 commit 不对应产物时应显式可见。

用法：uv run python tools/build.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import tomli_w

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent
BIN_DIR = TOOLS_DIR / "bin"

# 构建序（依赖序：无跨工程引用，按体积从小到大快速失败）
PROJECTS = [
    ("enum_extractor", TOOLS_DIR / "enum_extractor" / "enum_extractor.csproj"),
    ("injector", TOOLS_DIR / "injector" / "injector.csproj"),
    ("AlphaToolRuntime", TOOLS_DIR / "AlphaToolRuntime" / "AlphaToolRuntime.csproj"),
    ("card_text_oracle", TOOLS_DIR / "card_text_oracle" / "Oracle.csproj"),
]

# 部署单元：目标目录 → (源工程输出, 拷贝内容)。alphatool 单元 = 注入体 DLL（拷去游戏根的那份）。
# pattern 四类文件 = framework-dependent 部署全套：exe 仅是宿主启动器、代码在 dll、
# runtimeconfig/deps 供运行时定位与解析——手动只拷 exe 会静默运行旁边旧 dll（判例
# 2026-07-22 enum_extractor 更新无效）；本脚本先清空目标目录再拷贝，机制上免疫部分更新。
DEPLOY_UNITS = {
    "enum_extractor": {
        "project": "enum_extractor",
        "pattern": ["*.exe", "*.dll", "*.deps.json", "*.runtimeconfig.json"],
    },
    "injector": {
        "project": "injector",
        "pattern": ["*.exe", "*.dll", "*.deps.json", "*.runtimeconfig.json"],
    },
    "alphatool": {
        "project": "AlphaToolRuntime",
        "pattern": ["AlphaToolRuntime.dll"],
    },
    "card_text_oracle": {
        "project": "card_text_oracle",
        "pattern": ["*.exe", "*.dll", "*.deps.json", "*.runtimeconfig.json"],
    },
}

CONFIGURATION = "Release"


def run(cmd: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise SystemExit(f"命令失败: {' '.join(cmd)}")
    return result.stdout.strip()


def build_all() -> dict[str, Path]:
    """按序构建，返回 工程 → 输出目录（bin/<Configuration>/<TFM>/）。"""
    outputs = {}
    for name, csproj in PROJECTS:
        print(f"[build] {name}")
        run(["dotnet", "build", str(csproj), "-c", CONFIGURATION, "--nologo", "-v", "q"])
        base = csproj.parent / "bin" / CONFIGURATION
        tfm_dirs = [d for d in base.iterdir() if d.is_dir()]
        if len(tfm_dirs) != 1:
            raise SystemExit(f"{name}: 意外的输出布局 {base} -> {tfm_dirs}")
        outputs[name] = tfm_dirs[0]
    return outputs


def deploy(outputs: dict[str, Path]) -> dict[str, int]:
    """清空并重填各部署单元目录，返回 单元 → 文件数。"""
    counts = {}
    for unit, spec in DEPLOY_UNITS.items():
        src = outputs[spec["project"]]
        dst = BIN_DIR / unit
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir(parents=True)
        copied = 0
        for pattern in spec["pattern"]:
            for f in sorted(src.glob(pattern)):
                shutil.copy2(f, dst / f.name)
                copied += 1
        counts[unit] = copied
        print(f"[deploy] {unit}: {copied} files")
    return counts


def write_manifest(counts: dict[str, int]) -> None:
    commit = run(["git", "rev-parse", "HEAD"], cwd=ROOT)
    dirty = bool(run(["git", "status", "--porcelain"], cwd=ROOT))
    sdk = run(["dotnet", "--version"])
    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "source_commit": commit,
        "dirty": dirty,
        "sdk": sdk,
        "configuration": CONFIGURATION,
        "units": {
            unit: {"project": DEPLOY_UNITS[unit]["project"], "files": n}
            for unit, n in sorted(counts.items())
        },
    }
    dest = BIN_DIR / "MANIFEST.toml"
    with open(dest, "wb") as f:
        tomli_w.dump(manifest, f)
    flag = "（脏树构建——commit 戳不对应产物）" if dirty else ""
    print(f"[manifest] {dest.relative_to(ROOT)} commit={commit[:12]} dirty={dirty}{flag}")


def main() -> int:
    started = time.time()
    outputs = build_all()
    counts = deploy(outputs)
    write_manifest(counts)
    print(f"完成，用时 {time.time() - started:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
