import re
from functools import cached_property
from src.infra.base import InfraModule
from src.infra.paths import paths


class GameStringsModule(InfraModule):

    @cached_property
    def _source(self):
        path = paths.root() / "artifacts" / "full_cs" / "GameStrings.cs"
        if not path.exists():
            return self._err(f"GameStrings.cs not found: {path}")
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            return self._err(f"Failed to read GameStrings.cs: {e}")

    def is_available(self):
        """Return True if GameStrings.cs was loaded successfully."""
        return not self.is_error(self._source)

    def discover_maps(self):
        """Discover all s_*Names Map variables.

        Scans GameStrings.cs for all ``Map<EnumType, string>`` variable
        declarations and returns a mapping from variable name to enum class.

        Returns:
            dict[str, str] | ErrorSentinel: ``{variant_name: enum_class}``,
            e.g. ``{"s_raceNames": "TAG_RACE",
            "s_gameModeNames": "RewardItem.UnlockableGameMode"}``.
        """
        source = self._source
        if self.is_error(source):
            return source

        maps: dict[str, str] = {}
        # Matches: Map<TAG_RACE, string> s_raceNames
        # Also handles nested types: Map<RewardItem.UnlockableGameMode, string> s_gameModeNames
        for m in re.finditer(r'Map<([\w.]+),\s*string>\s+(\w+)', source):
            maps[m.group(2)] = m.group(1)

        if not maps:
            return self._err("No Map<EnumType, string> declarations found in GameStrings.cs")
        return maps

    def load_map(self, map_name: str):
        source = self._source
        if self.is_error(source):
            return source

        pattern = rf"{re.escape(map_name)}\s*=\s*new\s+Map"
        m = re.search(pattern, source)
        if not m:
            return self._err(f"Map not found: {map_name}")

        start = source.index("{", m.start())
        depth = 0
        i = start
        while i < len(source):
            ch = source[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        else:
            return self._err(f"Unclosed block in {map_name}")

        block = source[start:i + 1]

        entries: dict[str, str] = {}
        for m in re.finditer(r'\{\s*(\w+)\.(\w+)\s*,\s*"([^"]+)"\s*\}', block):
            entries[m.group(2)] = m.group(3)

        return entries


game_strings = GameStringsModule()
