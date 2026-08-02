"""Tests for builder_type_registry — CardTextBuilderType enum caching."""

import pytest

from src.infra.builder_type_registry import get_builder_type_names
import src.infra.builder_type_registry as btr_mod


@pytest.fixture(autouse=True)
def clear_cache():
    """Reset lru_cache before each test."""
    get_builder_type_names.cache_clear()


class TestGetBuilderTypeNames:
    def test_returns_dict_on_success(self, monkeypatch):
        fake = {0: "DEFAULT", 1: "JADE_GOLEM", 28: "MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS"}
        monkeypatch.setattr(
            btr_mod.enum_extractor, "extract",
            lambda name: fake if name == "Assets.Card.CardTextBuilderType" else None,
        )

        result = get_builder_type_names()

        assert result == fake
        assert 0 in result and result[0] == "DEFAULT"
        assert 28 in result and result[28] == "MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS"

    def test_returns_error_tuple_on_failure(self, monkeypatch):
        from src.infra.enum_extractor import enum_extractor
        monkeypatch.setattr(
            btr_mod.enum_extractor, "extract",
            lambda name: enum_extractor._err("DLL not found"),
        )

        result = get_builder_type_names()

        assert enum_extractor.is_error(result)
        assert "DLL not found" in enum_extractor.error_message(result)

    def test_cache_returns_same_object(self, monkeypatch):
        fake = {0: "DEFAULT"}
        call_count = 0

        def mock_extract(name):
            nonlocal call_count
            call_count += 1
            return fake

        monkeypatch.setattr(btr_mod.enum_extractor, "extract", mock_extract)

        r1 = get_builder_type_names()
        r2 = get_builder_type_names()
        r3 = get_builder_type_names()

        assert r1 is r2 is r3
        assert call_count == 1

    def test_cache_includes_errors(self, monkeypatch):
        from src.infra.enum_extractor import enum_extractor
        monkeypatch.setattr(
            btr_mod.enum_extractor, "extract",
            lambda name: enum_extractor._err("fail"),
        )

        r1 = get_builder_type_names()
        r2 = get_builder_type_names()

        assert enum_extractor.is_error(r1)
        assert r1 is r2  # error also cached

    def test_passes_correct_enum_type_name(self, monkeypatch):
        captured = []

        def mock_extract(name):
            captured.append(name)
            return {0: "DEFAULT"}

        monkeypatch.setattr(btr_mod.enum_extractor, "extract", mock_extract)

        get_builder_type_names()

        assert captured == ["Assets.Card.CardTextBuilderType"]
