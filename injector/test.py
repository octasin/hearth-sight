"""Injector 测试管线 —— 构建 → 部署 → 注入 → 冒烟测试."""
import argparse
import os
import shutil
import subprocess
import sys

GAME_DIR = r"D:\game\Hearthstone"
MANAGED_DIR = os.path.join(GAME_DIR, "Hearthstone_Data", "Managed")
TARGET_DLL = os.path.join(MANAGED_DIR, "Assembly-CSharp.dll")

# Paths relative to this script
INJECTOR_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_SRC_DIR = os.path.dirname(INJECTOR_DIR)             # tools/src/
RUNTIME_DIR = os.path.join(TOOLS_SRC_DIR, "AlphaToolRuntime")
INJECTED_DIR = os.path.join(TOOLS_SRC_DIR, "injected")
BIN_DIR = os.path.join(os.path.dirname(TOOLS_SRC_DIR), "bin")  # tools/bin/


def step(msg: str):
    print(f"\n=== {msg} ===")


def run(cmd: list[str], *, cwd: str | None = None) -> None:
    """Run a command; exit on failure."""
    print(f"  $ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        sys.exit(result.returncode)


def build_runtime() -> None:
    step("Build AlphaToolRuntime.dll")
    run(["dotnet", "build", "-c", "Release"], cwd=RUNTIME_DIR)


def build_injector() -> None:
    step("Build injector.exe")
    run(["dotnet", "build", "-c", "Release", "-r", "win-x64"], cwd=INJECTOR_DIR)


def deploy() -> None:
    step("Deploy to game")
    # AlphaToolRuntime.dll → game root
    src = os.path.join(RUNTIME_DIR, "bin", "Release", "netstandard2.0", "AlphaToolRuntime.dll")
    dst = os.path.join(GAME_DIR, "AlphaToolRuntime.dll")
    shutil.copy2(src, dst)
    print(f"  AlphaToolRuntime.dll -> {dst}")

    # injector binaries → tools/bin/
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


def run_smoke_test() -> None:
    step("Smoke test (injected)")
    smoke = os.path.join(INJECTED_DIR, "smoke_test.py")
    run(["uv", "run", "python", smoke])


def main() -> None:
    parser = argparse.ArgumentParser(description="Injector 测试管线")
    parser.add_argument("--restore", metavar="DIR",
                        help="还原指定备份目录的 DLL 到游戏目录（仅 DLL，不还原 Strings/dbf）")
    parser.add_argument("--skip-build", action="store_true",
                        help="跳过构建步骤（已手动构建时使用）")
    parser.add_argument("--smoke-only", action="store_true",
                        help="仅运行冒烟测试，跳过构建/部署/注入")
    parser.add_argument("--inject-only", action="store_true",
                        help="仅构建/部署/注入，不跑冒烟测试")
    args = parser.parse_args()

    if not args.smoke_only:
        if args.restore:
            restore_dlls(args.restore)
        if not args.skip_build:
            build_runtime()
            build_injector()
        deploy()
        run_injector()

    if not args.inject_only:
        run_smoke_test()


if __name__ == "__main__":
    main()
