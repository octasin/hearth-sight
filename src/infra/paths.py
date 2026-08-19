from functools import lru_cache
from pathlib import Path
from src.infra.base import InfraModule


class PathsModule(InfraModule):
    @lru_cache(maxsize=1)
    def game(self):
        for candidate in self._iter_candidates():
            if (candidate / "Hearthstone.exe").exists():
                return candidate
        return self._err("all strategies failed to locate Hearthstone installation")

    @lru_cache(maxsize=1)
    def root(self):
        return Path(__file__).parent.parent.parent

    def _iter_candidates(self):
        from src.infra.product_db import product_db
        result = self._bubble(product_db.read_install_path(), product_db)
        if not self.is_error(result):
            yield Path(result)


paths = PathsModule()
