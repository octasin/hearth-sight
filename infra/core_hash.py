import hashlib
from functools import lru_cache
from pathlib import Path
from src.infra.base import InfraModule
from src.infra.paths import paths


def hash_file(h, path: Path):
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)


def hash_dir(h, root: Path):
    files = sorted(p for p in root.rglob("*") if p.is_file())
    for f in files:
        hash_file(h, f)


class CoreHashModule(InfraModule):
    @lru_cache(maxsize=1)
    def compute(self):
        install_path = self._bubble(paths.game(), paths)
        if self.is_error(install_path):
            return install_path

        dbf_path = install_path / "Data" / "Win" / "dbf.unity3d"
        strings_dir = install_path / "Strings"

        if not dbf_path.is_file():
            return self._err(f"dbf.unity3d not found: {dbf_path}")
        if not strings_dir.is_dir():
            return self._err(f"Strings directory not found: {strings_dir}")

        h = hashlib.md5()
        hash_file(h, dbf_path)
        hash_dir(h, strings_dir)
        return h.hexdigest()


core_hash = CoreHashModule()
