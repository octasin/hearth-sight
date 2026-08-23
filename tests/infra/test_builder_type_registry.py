"""builder_type_registry——CardTextBuilderType 枚举提取的进程级缓存。

意图源: docs/specs/infra/builder_type_registry/spec.md（对 enum_extractor 的
薄封装；错误也缓存，进程内不恢复；只调一次 exe）。legacy 覆盖好，
monkeypatch 改 patch.object（战役风格规则：不用 monkeypatch）。
"""

from unittest.mock import patch

import pytest

from src.infra.builder_type_registry import get_builder_type_names
import src.infra.builder_type_registry as btr_mod
from src.infra.enum_extractor import enum_extractor


@pytest.fixture(autouse=True)
def clear_cache():
    """Reset lru_cache before each test."""
    get_builder_type_names.cache_clear()


def _extract_returning(value):
    return patch.object(
        btr_mod.enum_extractor, "extract",
        lambda name: value if name == "Assets.Card.CardTextBuilderType" else None,
    )


class TestGetBuilderTypeNames:
    def test_returns_dict_on_success(self):
        fake = {0: "DEFAULT", 1: "JADE_GOLEM", 28: "MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS"}
        with _extract_returning(fake):
            result = get_builder_type_names()
        assert result == fake

    def test_returns_error_tuple_on_failure(self):
        with _extract_returning(enum_extractor._err("DLL not found")):
            result = get_builder_type_names()
        assert enum_extractor.is_error(result)
        assert "DLL not found" in enum_extractor.error_message(result)

    def test_cache_calls_extract_once(self):
        fake = {0: "DEFAULT"}
        calls = []

        def counting_extract(name):
            calls.append(name)
            return fake

        with patch.object(btr_mod.enum_extractor, "extract", counting_extract):
            r1 = get_builder_type_names()
            r2 = get_builder_type_names()
            r3 = get_builder_type_names()
        assert r1 is r2 is r3
        assert calls == ["Assets.Card.CardTextBuilderType"]

    def test_cache_includes_errors(self):
        """spec：错误也缓存——进程内不会因重试恢复。"""
        with _extract_returning(enum_extractor._err("fail")):
            r1 = get_builder_type_names()
            r2 = get_builder_type_names()
        assert enum_extractor.is_error(r1)
        assert r1 is r2
