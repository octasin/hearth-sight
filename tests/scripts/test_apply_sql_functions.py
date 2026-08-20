"""apply_sql_functions 辅助函数单测（PG 交互部分靠活库 dry-run 验证，不入测试）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from scripts.apply_sql_functions import parse_function_name


def test_plain_name():
    assert parse_function_name(
        "-- note\nCREATE OR REPLACE FUNCTION card_class(p_dbf_id INT) ...") == "card_class"


def test_schema_qualified_name_stripped():
    assert parse_function_name(
        "CREATE OR REPLACE FUNCTION public.card_view_bob(v INT) RETURNS ...") == "card_view_bob"


def test_no_function_raises():
    with pytest.raises(ValueError):
        parse_function_name("SELECT 1;")
