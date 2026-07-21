import csv
from functools import lru_cache
from src.infra.base import InfraModule
from src.infra.paths import paths


class StringsModule(InfraModule):
    @lru_cache(maxsize=128)
    def load(self, locale: str, name: str):
        path_result = self._bubble(paths.game(), paths)
        if self.is_error(path_result):
            return path_result
        file_path = path_result / "Strings" / locale / f"{name}.txt"
        if not file_path.exists():
            return self._err(f"Strings file not found: {file_path}")
        result = {}
        try:
            with open(file_path, encoding="utf-8") as f:
                for row in csv.reader(f, delimiter="\t"):
                    if len(row) >= 2:
                        key = row[0]
                        value = row[1]
                        # 跳过注释行和空行（对应 C# LoadEntry 194 行）
                        if not key or key.startswith("#"):
                            continue
                        # Trim + DecodeWhitespaces（对应 C# LoadEntry 217 行）
                        result[key] = _decode_whitespaces(value.strip())
        except UnicodeDecodeError:
            return self._err(f"Strings file encoding error: {file_path}")
        return result


def _decode_whitespaces(text: str) -> str:
    """对应 C# TextUtils.DecodeWhitespaces — 将字面量 \\n \\t 转为真实字符。"""
    text = text.replace("\\n", "\n")
    text = text.replace("\\t", "\t")
    return text


strings = StringsModule()
