"""Bacon subset race — bacon_subset_race PG 表缓存（BACON_SUBSET_* tag → race_id）。

用法:
    from src.server.infra.bacon_subset_race import bacon_subset_race

    for subset_tag_id, race_id, sort_order in bacon_subset_race.entries():
        ...
    bacon_subset_race.tag_ids()      # 全部 subset tag id（表驱动，不硬编码）
    bacon_subset_race.tag_to_race(1591)  # → 24

sort_order 来自 card_race LEFT JOIN（race_id 26 融合怪无 card_race 行 → 999）。
标签翻译走 tag_enum variant s_raceNamesBattlegrounds（26=融合怪，非 s_raceNames 的"全部"）。
"""

from __future__ import annotations

from src.infra.pg import connect


class BaconSubsetRace:
    """bacon_subset_race 缓存。entries 按游戏序（sort_order, race_id）排列。"""

    def __init__(self) -> None:
        self._entries: list[tuple[int, int, int]] = []  # [(subset_tag_id, race_id, sort_order)]
        self._tag_map: dict[int, int] = {}              # subset_tag_id → race_id
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._load()

    def _load(self) -> None:
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT bsr.subset_tag_id, bsr.race_id, COALESCE(cr.sort_order, 999)
                FROM bacon_subset_race bsr
                LEFT JOIN card_race cr ON cr.race_id = bsr.race_id
                ORDER BY COALESCE(cr.sort_order, 999), bsr.race_id
            """)
            rows = [(int(r[0]), int(r[1]), int(r[2])) for r in cur.fetchall()]
        finally:
            conn.close()
        self._entries = rows
        self._tag_map = {tid: rid for tid, rid, _ in rows}
        self._loaded = True

    def load(self) -> None:
        """公开入口：确保已加载（幂等，可调用多次）。"""
        self._ensure_loaded()

    def reload(self) -> None:
        self._loaded = False
        self._load()

    def entries(self) -> list[tuple[int, int, int]]:
        """按游戏序排列的 [(subset_tag_id, race_id, sort_order), ...]。"""
        self._ensure_loaded()
        return list(self._entries)

    def tag_ids(self) -> list[int]:
        """全部 subset tag id（游戏序）。"""
        self._ensure_loaded()
        return [tid for tid, _, _ in self._entries]

    def tag_to_race(self, tag_id: int) -> int | None:
        """subset tag id → race_id。不存在返回 None。"""
        self._ensure_loaded()
        return self._tag_map.get(tag_id)


bacon_subset_race = BaconSubsetRace()
