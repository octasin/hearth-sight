"""InfraModule 基类——哨兵机制边界全集。

意图源: docs/specs/infra/base/spec.md（is_error = tuple 且首元素 is 实例哨兵；
跨模块哨兵互不相认；error_message 非 error 抛 TypeError；_bubble 跨模块转译）。
legacy 覆盖即标杆（含 () falsy 陷阱与跨模块隔离），原样保留。
"""

import pytest

from src.infra.base import InfraModule


class TestErr:
    def test_returns_tuple_with_sentinel(self):
        m = InfraModule()
        result = m._err("something failed")
        assert isinstance(result, tuple)
        assert result[0] is m._error
        assert result[1] == "something failed"


class TestIsError:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.m = InfraModule()

    def test_true_for_own_error(self):
        assert self.m.is_error(self.m._err("boom")) is True

    def test_false_for_none(self):
        assert self.m.is_error(None) is False

    def test_false_for_string(self):
        assert self.m.is_error("hello") is False

    def test_false_for_int(self):
        assert self.m.is_error(42) is False

    def test_false_for_path(self):
        from pathlib import Path
        assert self.m.is_error(Path("/tmp")) is False

    def test_false_for_list(self):
        assert self.m.is_error([]) is False

    def test_false_for_empty_tuple(self):
        # () is falsy → caught by 'and value' guard, returns () not False
        assert not self.m.is_error(())

    def test_false_for_other_module_error(self):
        """spec：哨兵按实例隔离——别的模块的错误对本模块只是普通值。"""
        other = InfraModule()
        assert self.m.is_error(other._err("other")) is False


class TestErrorMessage:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.m = InfraModule()

    def test_returns_message(self):
        assert self.m.error_message(self.m._err("boom")) == "boom"

    def test_raises_typeerror_for_non_error(self):
        with pytest.raises(TypeError):
            self.m.error_message("not an error")


class TestBubble:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.m1 = InfraModule()
        self.m2 = InfraModule()

    def test_converts_other_error_to_own(self):
        result = self.m1._bubble(self.m2._err("fail"), self.m2)
        assert self.m1.is_error(result)
        assert self.m1.error_message(result) == "fail"

    def test_passes_through_non_error(self):
        result = self.m1._bubble("ok", self.m2)
        assert result == "ok"

    def test_passes_through_own_error(self):
        own_err = self.m1._err("own fail")
        result = self.m1._bubble(own_err, self.m2)
        assert result is own_err
