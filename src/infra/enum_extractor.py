import json
import subprocess
from src.infra.base import InfraModule
from src.infra.paths import paths


class EnumExtractorModule(InfraModule):
    def extract(self, enum_type: str):
        path_result = self._bubble(paths.game(), paths)
        if self.is_error(path_result):
            return path_result

        dll_path = path_result / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"
        if not dll_path.exists():
            return self._err(f"Assembly-CSharp.dll not found: {dll_path}")

        exe_path = paths.root() / "tools" / "bin" / "enum_extractor" / "enum_extractor.exe"
        if not exe_path.exists():
            return self._err(f"enum_extractor.exe not found: {exe_path}")

        result = subprocess.run(
            [str(exe_path), str(dll_path), enum_type],
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        if result.returncode != 0:
            return self._err(result.stderr.strip())

        try:
            parsed = json.loads(result.stdout)
        except json.JSONDecodeError as e:
            return self._err(f"enum_extractor JSON parse error: {e}")

        return {int(k): v for k, v in parsed.items()}


enum_extractor = EnumExtractorModule()
