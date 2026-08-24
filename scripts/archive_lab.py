"""lab 实验归档：打包 → 校验 → 删源，一个动作完成（治理动作可执行化）。

用法: uv run python scripts/archive_lab.py <实验目录名或路径>
  例: uv run python scripts/archive_lab.py 2026-08-24-border-shape-probe

格式 zip（deflate）。testzip / PK 魔数 / 条目数任一不过则不删源目录；
目标 zip 已存在则拒绝（冻结包永不覆盖）。NOTES 骨架不在本校验
（verify_repo 对活跃目录的职责，避免双源真相）。
"""

import re
import shutil
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LAB = REPO / "lab"
DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    raw = sys.argv[1].strip("/\\ ")
    src = (LAB / raw).resolve()
    if src.parent != LAB.resolve() or not src.is_dir():
        print(f"不是 lab/ 下的实验目录: {raw}")
        return 2
    if not DATE_PREFIX_RE.match(src.name):
        print(f"实验目录名必须带日期前缀 YYYY-MM-DD-<topic>: {src.name}")
        return 2
    if not (src / "NOTES.md").is_file():
        print(f"{src.name}: 缺 NOTES.md——无结论的实验直接删，不归档")
        return 2
    dst = LAB / "archived" / f"{src.name}.zip"
    if dst.exists():
        print(f"归档已存在，冻结包永不覆盖: {dst}")
        return 2

    dst.parent.mkdir(exist_ok=True)
    files = sorted(p for p in src.rglob("*") if p.is_file())
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, f"{src.name}/{p.relative_to(src).as_posix()}")
    size_kb = dst.stat().st_size / 1024

    with zipfile.ZipFile(dst) as z:
        bad = z.testzip()
        n = len(z.namelist())
    with dst.open("rb") as f:
        magic = f.read(2)
    if bad is not None or magic != b"PK" or n != len(files) or n == 0:
        dst.unlink()
        print(f"归档自检失败 (bad={bad}, magic={magic!r}, {n}/{len(files)} 条)——"
              f"已删除坏包，源目录保留")
        return 1

    shutil.rmtree(src)
    print(f"archived: {dst.name}  {n} 条  {size_kb:.0f} KB  源目录已删除")
    return 0


if __name__ == "__main__":
    sys.exit(main())
