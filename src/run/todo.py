"""渲染 todo/ 卡片为 tmp_output/todo.html 并在默认浏览器打开（入口 run/todo.cmd）。

每次运行先重新扫描 todo/ 再渲染——打开的必是当前卡片状态，无过期可言。
"""

import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent.parent.parent
    out = root / "tmp_output" / "todo.html"
    ret = subprocess.run(
        [sys.executable, str(root / "scripts" / "gen_todo.py"), "--html", str(out)]
    ).returncode
    if ret == 0:
        try:
            os.startfile(out)
        except AttributeError:  # 非 Windows 兜底
            import webbrowser
            webbrowser.open(out.resolve().as_uri())
    return ret


main()
