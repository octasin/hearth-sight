"""dbf——dbf.unity3d asset 提取（UnityPy 封装）。

意图源: docs/specs/infra/dbf/spec.md（read_records 取 Records 列表/
read_event_map 取 m_Keys+m_Values 拉链/dbf 缺失或 asset 缺失 → 哨兵；
按 asset 名分槽缓存）。legacy 覆盖好，_read_container 是注入 seam
（UnityPy 打包层，真容器不属于单测范围）；docstring 补意图源标注。
"""

from unittest.mock import patch

import pytest

from src.infra.dbf import DbfModule


class TestReadRecords:
    def test_returns_records_list(self):
        m = DbfModule()
        fake_data = {"Records": [
            {"m_ID": 1, "m_name": {"m_locValues": {"zhCN": "测试"}}},
            {"m_ID": 2, "m_name": {"m_locValues": {"zhCN": "测试2"}}},
        ]}
        with patch.object(m, "_read_container", return_value=fake_data):
            result = m.read_records("CARD")
        assert result == fake_data["Records"]

    def test_error_when_env_fails(self):
        m = DbfModule()
        with patch.object(m, "_env", return_value=m._err("no dbf")):
            result = m.read_records("CARD")
        assert m.is_error(result)

    def test_error_when_missing_records_field(self):
        """spec：asset 存在但无 Records 字段 → 哨兵。"""
        m = DbfModule()
        with patch.object(m, "_read_container", return_value={"Other": []}):
            result = m.read_records("CARD")
        assert m.is_error(result)


class TestReadEventMap:
    def test_zips_keys_and_values(self):
        m = DbfModule()
        fake_data = {"m_Values": [1, 2, 3], "m_Keys": ["a", "b", "c"]}
        with patch.object(m, "_read_container", return_value=fake_data):
            result = m.read_event_map()
        assert result == {1: "a", 2: "b", 3: "c"}

    def test_error_when_missing_fields(self):
        m = DbfModule()
        with patch.object(m, "_read_container", return_value={"m_Values": [1]}):
            result = m.read_event_map()
        assert m.is_error(result)

    def test_error_when_env_fails(self):
        m = DbfModule()
        with patch.object(m, "_env", return_value=m._err("no dbf")):
            result = m.read_event_map()
        assert m.is_error(result)


class TestCaching:
    def test_read_records_caches_per_asset(self):
        m = DbfModule()
        fake_data = {"Records": [{"m_ID": 1}]}
        call_count = 0

        def counting_read(name):
            nonlocal call_count
            call_count += 1
            return fake_data

        with patch.object(m, "_read_container", side_effect=counting_read):
            m.read_records("CARD")
            m.read_records("CARD")
        assert call_count == 1

    def test_different_assets_cached_separately(self):
        m = DbfModule()
        card_data = {"Records": [{"m_ID": 1}]}
        tag_data = {"Records": [{"tagId": 48, "tagValue": 0}]}
        calls = []

        def routing_read(name):
            calls.append(name)
            return card_data if name == "CARD" else tag_data

        with patch.object(m, "_read_container", side_effect=routing_read):
            r1 = m.read_records("CARD")
            r2 = m.read_records("CARD_TAG")
        assert calls == ["CARD", "CARD_TAG"]
        assert r1 == card_data["Records"]
        assert r2 == tag_data["Records"]
