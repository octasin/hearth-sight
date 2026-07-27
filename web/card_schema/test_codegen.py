"""Validation-only tests for card_schema codegen — error cases that don't need PG.

All SQL generation behavior is covered by test_codegen_pg.py integration tests.
"""

import pytest

from src.server.card_schema.codegen import generate_view_sql


def _schema(**fields):
    return {"tag_types": {}, "fields": fields}


def _lock():
    return {"tag": {"enum": {}, "id": {"48": {"type": "number"}}}}


def _card_asset_registry():
    return {"fields": {}}


class TestValidation:
    def test_invalid_type_special_mismatch(self):
        schema = _schema(keywords={
            "label": "关键字", "type": "number", "special": "keyword",
        })
        with pytest.raises(ValueError, match="keyword.*enum_set"):
            generate_view_sql(schema, _lock(), _card_asset_registry())

    def test_missing_source_and_special(self):
        schema = _schema(bad={"label": "x", "type": "number"})
        with pytest.raises(ValueError, match="source.*special"):
            generate_view_sql(schema, _lock(), _card_asset_registry())

    def test_source_and_special_both_present(self):
        schema = _schema(bad={
            "label": "x", "type": "number",
            "source": {"source": "tag", "id": 48}, "special": "keyword",
        })
        with pytest.raises(ValueError, match="source.*special"):
            generate_view_sql(schema, _lock(), _card_asset_registry())

    def test_tag_id_not_in_lock(self):
        schema = _schema(cost={
            "label": "x", "type": "number", "source": {"source": "tag", "id": 999},
        })
        with pytest.raises(ValueError, match="lock"):
            generate_view_sql(schema, _lock(), _card_asset_registry())

    def test_direct_number_requires_number_tag(self):
        lock = _lock()
        lock["tag"]["id"]["48"] = {"type": "boolean", "bool_kind": "eq1"}
        schema = _schema(cost={
            "label": "x", "type": "number", "source": {"source": "tag", "id": 48},
        })
        with pytest.raises(ValueError, match="cannot feed"):
            generate_view_sql(schema, lock, _card_asset_registry())

    def test_direct_boolean_requires_boolean_tag(self):
        lock = _lock()
        lock["tag"]["id"]["48"] = {"type": "number"}
        schema = _schema(is_x={
            "label": "x", "type": "boolean", "source": {"source": "tag", "id": 48},
        })
        with pytest.raises(ValueError, match="cannot feed"):
            generate_view_sql(schema, lock, _card_asset_registry())

    def test_type_not_support_sources(self):
        schema = _schema(bad={
            "label": "x", "type": "number",
            "sources": [[{"source": "tag", "id": 48}]],
        })
        with pytest.raises(ValueError, match="does not support"):
            generate_view_sql(schema, _lock(), _card_asset_registry())
