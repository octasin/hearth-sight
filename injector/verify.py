"""verify.py — Decompile patched DLL with ilspycmd and check injection quality.

Usage:
    python verify.py <patched.dll>
"""

import subprocess
import sys
import tempfile
from pathlib import Path


CHECKS = [
    # (check_name, glob_pattern, required_strings)
    ("AlphaTool class present", "AlphaTool.cs", [
        "class AlphaTool",
        "public bool m_offlineMode",
        "public static AlphaTool Get()",
        "InitConsole",
    ]),
    ("SnapshotCamera class present", "SnapshotCamera.cs", [
        "class SnapshotCamera",
        "TakeObjectSnapshot",
        "SavePNG",
        "MakeSnapshotCamera",
    ]),
    ("HearthstoneApplication -offline branch", "**/HearthstoneApplication.cs", [
        "-offline",
        "离线模式",
    ]),
    ("AntiCheat URL patched", "**/AntiCheatManager.cs", [
        "acsdk.fbigame.com",
    ]),
]


def verify(patched_dll: Path) -> bool:
    """Decompile patched DLL and check all injection points. Returns True if all pass."""

    with tempfile.TemporaryDirectory(prefix="injector_verify_") as tmpdir:
        decompile_dir = Path(tmpdir) / "decompiled"
        decompile_dir.mkdir()

        # Step 1: Decompile
        print(f"[1/3] Decompiling {patched_dll}...")
        result = subprocess.run(
            ["ilspycmd", "-p", str(patched_dll), "-o", str(decompile_dir)],
            capture_output=True, text=True, encoding="utf-8",
        )
        if result.returncode != 0:
            print("  FAIL: ilspycmd failed!")
            print(result.stderr)
            return False
        print("  OK")

        # Step 2: Run checks
        print(f"[2/3] Running {len(CHECKS)} checks...")
        all_ok = True
        for name, glob_pattern, required in CHECKS:
            files = list(decompile_dir.glob(glob_pattern))
            if not files:
                print(f"  FAIL: {name} — file not found: {glob_pattern}")
                all_ok = False
                continue

            content = files[0].read_text(encoding="utf-8")
            missing = [s for s in required if s not in content]
            if missing:
                print(f"  FAIL: {name} — missing: {missing}")
                all_ok = False
            else:
                print(f"  PASS: {name}")

        # Step 3: Summary
        print(f"[3/3] {'ALL CHECKS PASSED' if all_ok else 'SOME CHECKS FAILED'}")
        return all_ok


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run python -m src.injector.verify <patched.dll>")
        sys.exit(1)

    dll = Path(sys.argv[1])
    if not dll.exists():
        print(f"ERROR: {dll} not found")
        sys.exit(1)

    ok = verify(dll)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
