from pathlib import Path
from src.infra.base import InfraModule


def _read_varint(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    shift = 0
    while pos < len(data):
        b = data[pos]
        pos += 1
        value |= (b & 0x7F) << shift
        shift += 7
        if not (b & 0x80):
            break
    return value, pos


def _skip(data: bytes, pos: int, wire_type: int) -> int:
    if wire_type == 0:
        _, pos = _read_varint(data, pos)
    elif wire_type == 1:
        pos += 8
    elif wire_type == 2:
        length, pos = _read_varint(data, pos)
        pos += length
    elif wire_type == 5:
        pos += 4
    return pos


def _walk(data: bytes, path: tuple[int, ...]) -> list[bytes]:
    if not path:
        return []
    target = path[0]
    remaining = path[1:]
    results: list[bytes] = []

    pos = 0
    while pos < len(data):
        tag, pos = _read_varint(data, pos)
        field_number = tag >> 3
        wire_type = tag & 0x07

        if field_number == target:
            if wire_type == 2:
                # length-delimited: read content
                length, pos = _read_varint(data, pos)
                content = data[pos:pos + length]
                pos += length
                if remaining:
                    results.extend(_walk(content, remaining))
                else:
                    results.append(content)
            else:
                # scalar: capture raw bytes (tag + value)
                # re-parse to get the exact range
                pass
        else:
            pos = _skip(data, pos, wire_type)

    return results


def walk(data: bytes, path: tuple[int, ...]):
    results = _walk(data, path)
    return results


def walk_one(data: bytes, path: tuple[int, ...]) -> bytes | None:
    results = _walk(data, path)
    return results[0] if results else None


class ProductDbModule(InfraModule):
    DB_PATH = Path("C:/ProgramData/Battle.net/Agent/product.db")

    def read_install_path(self):
        entry = self._find_hs_entry()
        if self.is_error(entry):
            return entry
        result = walk_one(entry, (3, 1))
        if result is None:
            return self._err("install_path (f3.f1) not found in hs_beta entry")
        return self._decode_field(result, "install_path")

    def read_version_str(self):
        entry = self._find_hs_entry()
        if self.is_error(entry):
            return entry
        result = walk_one(entry, (4, 1, 7))
        if result is None:
            return self._err("version_str (f4.f1.f7) not found in hs_beta entry")
        return self._decode_field(result, "version_str")

    def _find_hs_entry(self):
        if not self.DB_PATH.exists():
            return self._err(f"product.db not found: {self.DB_PATH}")
        try:
            data = self.DB_PATH.read_bytes()
        except OSError as e:
            return self._err(f"failed to read product.db: {e}")

        try:
            for entry_bytes in walk(data, (1,)):
                f1 = walk_one(entry_bytes, (1,))
                f2 = walk_one(entry_bytes, (2,))
                try:
                    if (f1 and f1.decode("utf-8") == "hs_beta") or \
                       (f2 and f2.decode("utf-8") == "hsb"):
                        return entry_bytes
                except UnicodeDecodeError:
                    continue
        except Exception:
            return self._err("protobuf parse error in product.db")
        return self._err("hs_beta entry not found in product.db")

    def _decode_field(self, data, field_name):
        """Decode bytes as UTF-8, return error tuple on failure."""
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            return self._err(f"{field_name} contains invalid UTF-8")


product_db = ProductDbModule()
