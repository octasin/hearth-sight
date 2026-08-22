"""Unit tests for sql_builder pure functions — no database needed."""

import pytest

from src.server.search.condition import NumberAtom, StringAtom
from src.server.search.sql_builder import (
    Params,
    Ref,
    _in_sql,
    _join_and,
    _join_or,
    _number_atom_sql,
    _string_atom,
    _string_match,
)


# ═══════════════════════════════════════════════════════════════════════
# Params
# ═══════════════════════════════════════════════════════════════════════


class TestParams:
    def test_bind_returns_unique_names(self):
        p = Params()
        a = p.bind(42)
        b = p.bind("hello")
        c = p.bind(3.14)
        assert a == "p_1"
        assert b == "p_2"
        assert c == "p_3"

    def test_same_value_reuses_same_name(self):
        p = Params()
        a = p.bind(42)
        b = p.bind(42)
        assert a == "p_1"
        assert b == "p_1"
        assert len(p) == 1

    def test_different_values_get_different_names(self):
        p = Params()
        names = {p.bind(v) for v in [1, 2, 3, 4, 5]}
        assert names == {"p_1", "p_2", "p_3", "p_4", "p_5"}
        assert len(p) == 5

    def test_as_dict_returns_param_name_to_value(self):
        p = Params()
        p.bind(10)
        p.bind("世界")
        d = p.as_dict()
        assert d == {"p_1": 10, "p_2": "世界"}

    def test_as_dict_returns_copy_not_reference(self):
        p = Params()
        p.bind(1)
        d1 = p.as_dict()
        d1["extra"] = "hack"
        assert "extra" not in p.as_dict()

    def test_len_counts_unique_bindings(self):
        p = Params()
        assert len(p) == 0
        p.bind(1)
        assert len(p) == 1
        p.bind(2)
        assert len(p) == 2
        p.bind(1)  # dedup
        assert len(p) == 2

    def test_none_value_handled(self):
        p = Params()
        name = p.bind(None)
        assert name == "p_1"
        assert p.as_dict() == {"p_1": None}

    def test_tuple_value_handled(self):
        p = Params()
        name = p.bind((1, 2))
        assert name == "p_1"
        assert p.as_dict() == {"p_1": (1, 2)}

# ═══════════════════════════════════════════════════════════════════════
# _join_and
# ═══════════════════════════════════════════════════════════════════════


class TestJoinAnd:
    def test_single_returns_unchanged(self):
        assert _join_and(["a = 1"]) == "a = 1"

    def test_two_wraps_in_and(self):
        result = _join_and(["a = 1", "b = 2"])
        assert result == "(a = 1 AND b = 2)"

    def test_three_wraps_in_and(self):
        result = _join_and(["x", "y", "z"])
        assert result == "(x AND y AND z)"

    def test_empty_not_handled_by_function(self):
        # The function doesn't guard against empty lists; that's the caller's job.
        # Calling with empty list produces "()" — just documenting the behavior.
        assert _join_and([]) == "()"


# ═══════════════════════════════════════════════════════════════════════
# _join_or
# ═══════════════════════════════════════════════════════════════════════


class TestJoinOr:
    def test_single_returns_unchanged(self):
        assert _join_or(["a = 1"]) == "a = 1"

    def test_two_wraps_in_or(self):
        result = _join_or(["x = 1", "y = 2"])
        assert result == "(x = 1 OR y = 2)"

    def test_three_wraps_in_or(self):
        result = _join_or(["a", "b", "c"])
        assert result == "(a OR b OR c)"

    def test_empty_not_handled_by_function(self):
        assert _join_or([]) == "()"


# ═══════════════════════════════════════════════════════════════════════
# _in_sql
# ═══════════════════════════════════════════════════════════════════════


class TestInSql:
    def test_single_value(self):
        p = Params()
        sql = _in_sql([5], False, "col", p)
        assert sql == "col IN (%(p_1)s)"
        assert p.as_dict() == {"p_1": 5}

    def test_multiple_values(self):
        p = Params()
        sql = _in_sql([1, 2, 3], False, "my_col", p)
        assert sql == "my_col IN (%(p_1)s, %(p_2)s, %(p_3)s)"
        assert p.as_dict() == {"p_1": 1, "p_2": 2, "p_3": 3}

    def test_negated_single_value(self):
        p = Params()
        sql = _in_sql([7], True, "x", p)
        assert sql == "NOT (x IN (%(p_1)s))"

    def test_negated_multiple_values(self):
        p = Params()
        sql = _in_sql([1, 2], True, "c", p)
        assert sql == "NOT (c IN (%(p_1)s, %(p_2)s))"

    def test_null_only(self):
        p = Params()
        sql = _in_sql([None], False, "col", p)
        assert sql == "col IS NULL"
        assert len(p) == 0

    def test_null_negated(self):
        p = Params()
        sql = _in_sql([None], True, "col", p)
        assert sql == "col IS NOT NULL"
        assert len(p) == 0

    def test_value_with_null(self):
        p = Params()
        sql = _in_sql([1, None], False, "col", p)
        assert sql == "(col IN (%(p_1)s) OR col IS NULL)"
        assert p.as_dict() == {"p_1": 1}

    def test_value_with_null_negated(self):
        p = Params()
        sql = _in_sql([1, None], True, "col", p)
        assert sql == "(NOT (col IN (%(p_1)s)) AND col IS NOT NULL)"
        assert p.as_dict() == {"p_1": 1}

    def test_multiple_values_with_null(self):
        p = Params()
        sql = _in_sql([1, 2, None], False, "c", p)
        assert sql == "(c IN (%(p_1)s, %(p_2)s) OR c IS NULL)"
        assert p.as_dict() == {"p_1": 1, "p_2": 2}

    def test_multiple_values_with_null_negated(self):
        p = Params()
        sql = _in_sql([5, None], True, "score", p)
        assert sql == "(NOT (score IN (%(p_1)s)) AND score IS NOT NULL)"


# ═══════════════════════════════════════════════════════════════════════
# _number_atom_sql
# ═══════════════════════════════════════════════════════════════════════


class TestNumberAtomSql:
    # -- op="in" --------------------------------------------------------

    def test_in_basic(self):
        atom: NumberAtom = {"op": "in", "negated": False, "values": [1, 2, 3]}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost IN (%(p_1)s, %(p_2)s, %(p_3)s)"
        assert p.as_dict() == {"p_1": 1, "p_2": 2, "p_3": 3}

    def test_in_negated(self):
        atom: NumberAtom = {"op": "in", "negated": True, "values": [1, 2]}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "NOT (cost IN (%(p_1)s, %(p_2)s))"

    def test_in_with_null(self):
        atom: NumberAtom = {"op": "in", "negated": False, "values": [None]}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost IS NULL"

    def test_in_negated_with_null(self):
        atom: NumberAtom = {"op": "in", "negated": True, "values": [None]}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost IS NOT NULL"

    def test_in_mixed_value_and_null(self):
        atom: NumberAtom = {"op": "in", "negated": False, "values": [1, None]}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "(cost IN (%(p_1)s) OR cost IS NULL)"

    # -- op="gt" --------------------------------------------------------

    def test_gt(self):
        atom: NumberAtom = {"op": "gt", "negated": False, "value": 5}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost > %(p_1)s"
        assert p.as_dict() == {"p_1": 5}

    def test_gt_negated_flips_to_lte(self):
        atom: NumberAtom = {"op": "gt", "negated": True, "value": 3}
        p = Params()
        sql = _number_atom_sql(atom, "n", p)
        assert sql == "n <= %(p_1)s"

    # -- op="gte" -------------------------------------------------------

    def test_gte(self):
        atom: NumberAtom = {"op": "gte", "negated": False, "value": 0}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost >= %(p_1)s"

    def test_gte_negated_flips_to_lt(self):
        atom: NumberAtom = {"op": "gte", "negated": True, "value": 5}
        p = Params()
        sql = _number_atom_sql(atom, "atk", p)
        assert sql == "atk < %(p_1)s"

    # -- op="lt" --------------------------------------------------------

    def test_lt(self):
        atom: NumberAtom = {"op": "lt", "negated": False, "value": 10}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost < %(p_1)s"

    def test_lt_negated_flips_to_gte(self):
        atom: NumberAtom = {"op": "lt", "negated": True, "value": 3}
        p = Params()
        sql = _number_atom_sql(atom, "hp", p)
        assert sql == "hp >= %(p_1)s"

    # -- op="lte" -------------------------------------------------------

    def test_lte(self):
        atom: NumberAtom = {"op": "lte", "negated": False, "value": 7}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost <= %(p_1)s"

    def test_lte_negated_flips_to_gt(self):
        atom: NumberAtom = {"op": "lte", "negated": True, "value": 4}
        p = Params()
        sql = _number_atom_sql(atom, "atk", p)
        assert sql == "atk > %(p_1)s"

    # -- op="between" ---------------------------------------------------

    def test_between(self):
        atom: NumberAtom = {"op": "between", "negated": False, "low": 1, "high": 3}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "cost BETWEEN %(p_1)s AND %(p_2)s"
        assert p.as_dict() == {"p_1": 1, "p_2": 3}

    def test_between_negated(self):
        atom: NumberAtom = {"op": "between", "negated": True, "low": 0, "high": 5}
        p = Params()
        sql = _number_atom_sql(atom, "cost", p)
        assert sql == "NOT (cost BETWEEN %(p_1)s AND %(p_2)s)"


# ═══════════════════════════════════════════════════════════════════════
# _string_atom
# ═══════════════════════════════════════════════════════════════════════


class TestStringAtom:
    def test_substring_binds_wildcards(self):
        atom: StringAtom = {"format": "substring", "negated": False, "value": "火球"}
        p = Params()
        sql = _string_atom(atom, "col", p)
        assert sql == "col ILIKE %(p_1)s"
        assert p.as_dict() == {"p_1": "%火球%"}

    def test_substring_negated(self):
        atom: StringAtom = {"format": "substring", "negated": True, "value": "冰"}
        p = Params()
        sql = _string_atom(atom, "name", p)
        assert sql == "name NOT ILIKE %(p_1)s"
        assert p.as_dict() == {"p_1": "%冰%"}

    def test_exact(self):
        atom: StringAtom = {"format": "exact", "negated": False, "value": "火球术"}
        p = Params()
        sql = _string_atom(atom, "col", p)
        assert sql == "col = %(p_1)s"
        assert p.as_dict() == {"p_1": "火球术"}

    def test_exact_negated(self):
        atom: StringAtom = {"format": "exact", "negated": True, "value": "垃圾"}
        p = Params()
        sql = _string_atom(atom, "name", p)
        assert sql == "name != %(p_1)s"
        assert p.as_dict() == {"p_1": "垃圾"}

    def test_regex(self):
        atom: StringAtom = {"format": "regex", "negated": False, "value": "\\d+"}
        p = Params()
        sql = _string_atom(atom, "col", p)
        assert sql == "col ~ %(p_1)s"
        assert p.as_dict() == {"p_1": "\\d+"}

    def test_regex_negated(self):
        atom: StringAtom = {"format": "regex", "negated": True, "value": "^火"}
        p = Params()
        sql = _string_atom(atom, "col", p)
        assert sql == "col !~ %(p_1)s"
        assert p.as_dict() == {"p_1": "^火"}


# ═══════════════════════════════════════════════════════════════════════
# _string_match (no-negated single-column helper)
# ═══════════════════════════════════════════════════════════════════════


class TestStringMatch:
    def test_substring_binds_wildcards(self):
        p = Params()
        sql = _string_match("substring", "火球", "(ct.plain_text ->> 'zhCN')", p)
        assert sql == "(ct.plain_text ->> 'zhCN') ILIKE %(p_1)s"
        assert p.as_dict() == {"p_1": "%火球%"}

    def test_exact_no_wildcards(self):
        p = Params()
        sql = _string_match("exact", "火球术", "col", p)
        assert sql == "col = %(p_1)s"
        assert p.as_dict() == {"p_1": "火球术"}

    def test_regex(self):
        p = Params()
        sql = _string_match("regex", "\\d+", "col", p)
        assert sql == "col ~ %(p_1)s"
        assert p.as_dict() == {"p_1": "\\d+"}


# ═══════════════════════════════════════════════════════════════════════
# keywords / ref_keywords EXISTS 条件（判例 2026-08-22：曾误写
# `value = 1 AND 标志=true`，出生即错——ref 侧 value 对纯引用行恒 0，
# 7224 行纯引用全部漏检。修正=读物化真值表列，同 has_tag/has_ref_tag）
# ═══════════════════════════════════════════════════════════════════════


class TestKeywordCondition:
    @staticmethod
    def _cond(t: str) -> dict:
        atom = {"labels": ["嘲讽"], "negated": False}
        return {"type": t, "values": ((atom,),)}

    def test_keywords_reads_value_column(self, monkeypatch):
        from src.server.search.sql_builder import _special as sp
        monkeypatch.setattr(sp, "_find_tags_by_name", lambda labels: [190])
        sql, _ = sp._build_special_keywords(self._cond("special.keywords"), Params(), Ref())
        assert "value > 0" in sql
        assert "is_power_keyword" not in sql
        assert "ref_value" not in sql

    def test_ref_keywords_reads_ref_value_column(self, monkeypatch):
        from src.server.search.sql_builder import _special as sp
        monkeypatch.setattr(sp, "_find_tags_by_name", lambda labels: [190])
        sql, _ = sp._build_special_ref_keywords(self._cond("special.ref_keywords"), Params(), Ref())
        assert "ref_value > 0" in sql
        assert "is_reference" not in sql
        assert ".value" not in sql  # 不读 value——纯引用行 (r=1,pk=0) value=0

    def test_negation_wraps_condition(self, monkeypatch):
        from src.server.search.sql_builder import _special as sp
        monkeypatch.setattr(sp, "_find_tags_by_name", lambda labels: [190])
        cond = {"type": "special.keywords",
                "values": (({"labels": ["嘲讽"], "negated": True},),)}
        sql, _ = sp._build_special_keywords(cond, Params(), Ref())
        assert sql.startswith("NOT (")
        assert "value > 0" in sql
