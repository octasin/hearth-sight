"""Tests for dbf — UnityPy asset extraction."""

from unittest.mock import patch

import pytest

from src.infra.dbf import DbfModule


class TestReadRecords:
    def test_returns_list(self, tmp_path):
        m = DbfModule()
        fake_data = {"Records": [
            {"m_ID": 1, "m_name": {"m_locValues": {"zhCN": "测试"}}},
            {"m_ID": 2, "m_name": {"m_locValues": {"zhCN": "测试2"}}},
        ]}
        with patch.object(m, "_read_container", return_value=fake_data):
            result = m.read_records("CARD")
        assert isinstance(result, list)
        assert len(result) == 2

    def test_error_when_container_fails(self):
        m = DbfModule()
        with patch.object(m, "_env", return_value=m._err("no dbf")):
            result = m.read_records("CARD")
        assert m.is_error(result)

    def test_error_when_missing_records_field(self):
        m = DbfModule()
        with patch.object(m, "_read_container", return_value={"Other": []}):
            result = m.read_records("CARD")
        assert m.is_error(result)


class TestReadEventMap:
    def test_returns_dict(self):
        m = DbfModule()
        fake_data = {"m_Values": [1, 2, 3], "m_Keys": ["a", "b", "c"]}
        with patch.object(m, "_read_container", return_value=fake_data):
            result = m.read_event_map()
        assert isinstance(result, dict)
        assert result == {1: "a", 2: "b", 3: "c"}

    def test_error_when_missing_fields(self):
        m = DbfModule()
        with patch.object(m, "_read_container", return_value={"m_Values": [1]}):
            result = m.read_event_map()
        assert m.is_error(result)

    def test_error_when_container_fails(self):
        m = DbfModule()
        with patch.object(m, "_env", return_value=m._err("no dbf")):
            result = m.read_event_map()
        assert m.is_error(result)


class TestCaching:
    def test_read_records_caches_result(self):
        m = DbfModule()
        fake_data = {"Records": [{"m_ID": 1}]}
        call_count = 0

        def mock_read_container(name):
            nonlocal call_count
            call_count += 1
            return fake_data

        with patch.object(m, "_read_container", side_effect=mock_read_container):
            m.read_records("CARD")
            m.read_records("CARD")
        assert call_count == 1

    def test_different_assets_not_cached_together(self):
        m = DbfModule()
        card_data = {"Records": [{"m_ID": 1}]}
        tag_data = {"Records": [{"tagId": 48, "tagValue": 0}]}
        calls = []

        def mock_read_container(name):
            calls.append(name)
            return card_data if name == "CARD" else tag_data

        with patch.object(m, "_read_container", side_effect=mock_read_container):
            r1 = m.read_records("CARD")
            r2 = m.read_records("CARD_TAG")
        assert len(calls) == 2
        assert r1 == card_data["Records"]
        assert r2 == tag_data["Records"]
