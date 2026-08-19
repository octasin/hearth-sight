"""Tests for game enums."""

from src.server.infra.game_tag import CardSet, CardType, GameTag


class TestGameTag:
    def test_member_access(self):
        assert GameTag.COST == 48
        assert GameTag.CLASS == 199

    def test_reverse_lookup(self):
        assert GameTag(48) is GameTag.COST
        assert GameTag(199) is GameTag.CLASS

    def test_int(self):
        assert int(GameTag.COST) == 48
        assert isinstance(GameTag.COST, int)


class TestCardType:
    def test_member_access(self):
        assert CardType.HERO == 3
        assert CardType.MINION == 4
        assert CardType.SPELL == 5

    def test_reverse_lookup(self):
        assert CardType(3) is CardType.HERO


class TestCardSet:
    def test_member_access(self):
        assert CardSet.BATTLEGROUNDS == 1453

    def test_reverse_lookup(self):
        assert CardSet(1453) is CardSet.BATTLEGROUNDS
