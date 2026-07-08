"""Injector test pipeline — restore backup DLLs → build → deploy → inject → verify.

Game directory resolution (priority order):
  1. --game-dir CLI argument
  2. HEARTHSTONE_DIR environment variable
  3. Default: D:/game/Hearthstone (prints warning if missing)
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # Python < 3.11 fallback

# ── Path resolution ──────────────────────────────────────────────────────────

SCRIPT_DIR = Path(__file__).resolve().parent           # tools/src/injector/
TOOLS_SRC_DIR = SCRIPT_DIR.parent                      # tools/src/
TOOLS_DIR = TOOLS_SRC_DIR.parent                       # tools/
PROJECT_ROOT = TOOLS_DIR.parent                        # hearthstone/
RUNTIME_DIR = TOOLS_SRC_DIR / "AlphaToolRuntime"
BIN_DIR = TOOLS_DIR / "bin"
LAST_BACKUP_TOML = PROJECT_ROOT / "store" / "backups" / ".last_backup.toml"

MANAGED_SUBDIR = Path("Hearthstone_Data") / "Managed"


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


# ── Helpers ──────────────────────────────────────────────────────────────────

def step(msg: str) -> None:
    print(f"\n=== {msg} ===")


def run(cmd: list[str], *, cwd: Path | None = None) -> None:
    """Run a command; exit on failure."""
    print(f"  $ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        sys.exit(result.returncode)


def get_latest_backup_dir() -> Path:
    """Read .last_backup.toml and resolve to the backup directory path."""
    if not LAST_BACKUP_TOML.exists():
        print(f"FAILED: {LAST_BACKUP_TOML} not found — run with --no-restore or create a backup first")
        sys.exit(1)
    try:
        with open(LAST_BACKUP_TOML, "rb") as f:
            data = tomllib.load(f)
        version_name = data["version_name"]
        backup_date = data["backup_date"]
    except KeyError as e:
        print(f"FAILED: {LAST_BACKUP_TOML} missing key: {e}")
        sys.exit(1)

    backup_dir = LAST_BACKUP_TOML.parent / f"{version_name}_{backup_date}"
    if not backup_dir.is_dir():
        print(f"FAILED: backup dir not found: {backup_dir}")
        sys.exit(1)
    return backup_dir


# ── Build steps ──────────────────────────────────────────────────────────────

def build_runtime() -> None:
    step("Build AlphaToolRuntime.dll")
    run(["dotnet", "build", "-c", "Release"], cwd=RUNTIME_DIR)


def build_injector() -> None:
    step("Build injector.exe")
    run(["dotnet", "build", "-c", "Release", "-r", "win-x64"], cwd=SCRIPT_DIR)


def deploy(game_dir: Path) -> None:
    step("Deploy to game")
    runtime_src = RUNTIME_DIR / "bin" / "Release" / "netstandard2.0" / "AlphaToolRuntime.dll"
    runtime_dst = game_dir / "AlphaToolRuntime.dll"
    if not runtime_src.exists():
        print(f"FAILED: AlphaToolRuntime.dll not built at {runtime_src}")
        sys.exit(1)
    shutil.copy2(runtime_src, runtime_dst)
    print(f"  AlphaToolRuntime.dll -> {runtime_dst}")

    release_dir = SCRIPT_DIR / "bin" / "Release" / "net10.0" / "win-x64"
    if not release_dir.exists():
        print(f"FAILED: injector build output not found at {release_dir}")
        sys.exit(1)
    for f in ["injector.exe", "injector.dll",
              "Mono.Cecil.dll", "Mono.Cecil.Rocks.dll",
              "Mono.Cecil.Pdb.dll", "Mono.Cecil.Mdb.dll"]:
        src = release_dir / f
        if src.exists():
            shutil.copy2(src, BIN_DIR / f)
    print(f"  injector.exe (+ deps) -> {BIN_DIR}")


# ── Restore ──────────────────────────────────────────────────────────────────

def restore_dlls(backup_dir: Path, managed_dir: Path) -> None:
    step(f"Restore DLLs from {backup_dir}")
    managed_backup = backup_dir / "Managed"
    if not managed_backup.is_dir():
        print(f"FAILED: Managed/ not found in {backup_dir}")
        sys.exit(1)
    for f in ["Assembly-CSharp.dll", "Assembly-CSharp-firstpass.dll"]:
        src = managed_backup / f
        if src.exists():
            shutil.copy2(src, managed_dir / f)
            print(f"  {f}")


# ── Injection ────────────────────────────────────────────────────────────────

def run_injector(target_dll: Path) -> None:
    step("Run injector")
    injector_exe = BIN_DIR / "injector.exe"
    if not injector_exe.exists():
        print(f"FAILED: injector.exe not found at {injector_exe}")
        sys.exit(1)
    run([str(injector_exe), "--verbose", str(target_dll)])


def verify_injection(target_dll: Path) -> None:
    """Use injector --verify to confirm injection."""
    step("Verify injection")
    injector_exe = BIN_DIR / "injector.exe"
    run([str(injector_exe), "--verify", str(target_dll)])


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Injector test pipeline — restore → build → deploy → inject → verify")
    parser.add_argument("--game-dir", metavar="PATH",
                        help="Game root directory (or set HEARTHSTONE_DIR env var)")
    parser.add_argument("--no-restore", action="store_true",
                        help="Skip DLL restore, inject current game DLL directly")
    parser.add_argument("--restore", metavar="DIR",
                        help="Restore from specific backup directory (default: auto-detect from .last_backup.toml)")
    parser.add_argument("--skip-build", action="store_true",
                        help="Skip build steps (use when already built)")
    parser.add_argument("--no-verify", action="store_true",
                        help="Skip post-injection verification")
    args = parser.parse_args()

    game_dir = get_game_dir(args.game_dir)
    managed_dir = game_dir / MANAGED_SUBDIR
    target_dll = managed_dir / "Assembly-CSharp.dll"

    if not managed_dir.exists():
        print(f"FAILED: Managed directory not found: {managed_dir}")
        print(f"  Is the game installed at {game_dir}?")
        sys.exit(1)

    if args.restore:
        restore_dlls(Path(args.restore), managed_dir)
    elif not args.no_restore:
        restore_dlls(get_latest_backup_dir(), managed_dir)

    if not args.skip_build:
        os.environ["HEARTHSTONE_MANAGED_DIR"] = str(managed_dir)
        build_runtime()
        build_injector()
    deploy(game_dir)
    run_injector(target_dll)

    if not args.no_verify:
        verify_injection(target_dll)


if __name__ == "__main__":
    main()
