"""Injector 测试管线 —— 还原备份 DLL → 构建 → 部署 → 注入."""
import argparse
import os
import shutil
import subprocess
import sys

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # Python < 3.11 fallback

GAME_DIR = r"D:\game\Hearthstone"
MANAGED_DIR = os.path.join(GAME_DIR, "Hearthstone_Data", "Managed")
TARGET_DLL = os.path.join(MANAGED_DIR, "Assembly-CSharp.dll")

# Paths relative to this script
INJECTOR_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_SRC_DIR = os.path.dirname(INJECTOR_DIR)             # tools/src/
RUNTIME_DIR = os.path.join(TOOLS_SRC_DIR, "AlphaToolRuntime")
BIN_DIR = os.path.join(os.path.dirname(TOOLS_SRC_DIR), "bin")  # tools/bin/

# Latest backup tracker
LAST_BACKUP_TOML = os.path.join(
    os.path.dirname(os.path.dirname(TOOLS_SRC_DIR)),  # tools/src → tools → project root
    "store", "backups", ".last_backup.toml",
)


def step(msg: str):
    print(f"\n=== {msg} ===")


def run(cmd: list[str], *, cwd: str | None = None) -> None:
    """Run a command; exit on failure."""
    print(f"  $ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        sys.exit(result.returncode)


def get_latest_backup_dir() -> str:
    """Read .last_backup.toml and resolve to the backup directory path."""
    if not os.path.exists(LAST_BACKUP_TOML):
        print(f"FAILED: {LAST_BACKUP_TOML} not found")
        sys.exit(1)
    with open(LAST_BACKUP_TOML, "rb") as f:
        data = tomllib.load(f)
    version_name = data["version_name"]
    backup_date = data["backup_date"]
    backup_dir = os.path.join(os.path.dirname(LAST_BACKUP_TOML),
                              f"{version_name}_{backup_date}")
    if not os.path.isdir(backup_dir):
        print(f"FAILED: backup dir not found: {backup_dir}")
        sys.exit(1)
    return backup_dir


def build_runtime() -> None:
    step("Build AlphaToolRuntime.dll")
    run(["dotnet", "build", "-c", "Release"], cwd=RUNTIME_DIR)


def build_injector() -> None:
    step("Build injector.exe")
    run(["dotnet", "build", "-c", "Release", "-r", "win-x64"], cwd=INJECTOR_DIR)


def deploy() -> None:
    step("Deploy to game")
    src = os.path.join(RUNTIME_DIR, "bin", "Release", "netstandard2.0", "AlphaToolRuntime.dll")
    dst = os.path.join(GAME_DIR, "AlphaToolRuntime.dll")
    shutil.copy2(src, dst)
    print(f"  AlphaToolRuntime.dll -> {dst}")

    release_dir = os.path.join(INJECTOR_DIR, "bin", "Release", "net10.0", "win-x64")
    for f in ["injector.exe", "injector.dll",
              "Mono.Cecil.dll", "Mono.Cecil.Rocks.dll",
              "Mono.Cecil.Pdb.dll", "Mono.Cecil.Mdb.dll"]:
        shutil.copy2(os.path.join(release_dir, f), os.path.join(BIN_DIR, f))
    print(f"  injector.exe (+ deps) -> {BIN_DIR}")


def restore_dlls(backup_dir: str) -> None:
    step(f"Restore DLLs from {backup_dir}")
    managed_backup = os.path.join(backup_dir, "Managed")
    if not os.path.isdir(managed_backup):
        print(f"FAILED: Managed/ not found in {backup_dir}")
        sys.exit(1)
    for f in ["Assembly-CSharp.dll", "Assembly-CSharp-firstpass.dll"]:
        src = os.path.join(managed_backup, f)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(MANAGED_DIR, f))
            print(f"  {f}")


def run_injector() -> None:
    step("Run injector")
    injector_exe = os.path.join(BIN_DIR, "injector.exe")
    run([injector_exe, "--verbose", TARGET_DLL])


def main() -> None:
    parser = argparse.ArgumentParser(description="Injector 测试管线 — 还原 → 构建 → 部署 → 注入")
    parser.add_argument("--no-restore", action="store_true",
                        help="跳过 DLL 还原，直接对当前游戏 DLL 注入")
    parser.add_argument("--restore", metavar="DIR",
                        help="从指定备份目录还原 DLL（默认：自动读取 .last_backup.toml）")
    parser.add_argument("--skip-build", action="store_true",
                        help="跳过构建步骤（已手动构建时使用）")
    args = parser.parse_args()

    if args.restore:
        restore_dlls(args.restore)
    elif not args.no_restore:
        restore_dlls(get_latest_backup_dir())

    if not args.skip_build:
        build_runtime()
        build_injector()
    deploy()
    run_injector()


if __name__ == "__main__":
    main()
