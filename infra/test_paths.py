"""Tests for paths module."""

from pathlib import Path

from src.infra.paths import paths


class TestRoot:
    def test_returns_path(self):
        result = paths.root()
        assert isinstance(result, Path)

    def test_consistent_on_repeated_calls(self):
        r1 = paths.root()
        r2 = paths.root()
        assert r1 == r2


class TestGame:
    def test_returns_path_when_game_installed(self):
        """If Hearthstone is installed, game() returns a Path to the install."""
        result = paths.game()
        if paths.is_error(result):
            pytest.skip(f"Game not installed: {paths.error_message(result)}")
        assert isinstance(result, Path)
        assert (result / "Hearthstone.exe").exists()
