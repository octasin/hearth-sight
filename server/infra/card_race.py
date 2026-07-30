"""Card race — card_race PG 表缓存。

用法:
    from src.server.infra.card_race import card_race

    for race_id, tag_id, sort_order in card_race.entries():
        ...
"""

from __future__ import annotations

from src.infra.pg import connect


class CardRace:
    """card_race 缓存。按 sort_order 升序，sort_order=-1 的排在末尾。"""

    def __init__(self) -> None:
        self._entries: list[tuple[int, int, int]] = []  # [(race_id, tag_id, sort_order), ...]
        self._tag_map: dict[int, int] = {}              # tag_id → race_id
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._load()

    def _load(self) -> None:
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute("SELECT race_id, tag_id, sort_order FROM card_race ORDER BY sort_order, race_id")
            rows = [(int(r[0]), int(r[1]), int(r[2])) for r in cur.fetchall()]
        finally:
            conn.close()

        # 有 sort_order 的在前，-1 的在后
        ordered = [r for r in rows if r[2] >= 0] + [r for r in rows if r[2] < 0]
        self._entries = ordered
        self._tag_map = {tag_id: race_id for race_id, tag_id, _ in ordered}
        self._loaded = True

    def load(self) -> None:
        """公开入口：确保已加载（幂等，可调用多次）。"""
        self._ensure_loaded()

    def reload(self) -> None:
        self._loaded = False
        self._load()

    def entries(self) -> list[tuple[int, int, int]]:
        """按显示顺序排列的 [(race_id, tag_id, sort_order), ...]."""
        self._ensure_loaded()
        return list(self._entries)

    def tag_to_race(self, tag_id: int) -> int | None:
        """tag_id → race_id。不存在返回 None。"""
        self._ensure_loaded()
        return self._tag_map.get(tag_id)


card_race = CardRace()
