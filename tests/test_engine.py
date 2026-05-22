"""Unit tests for the Hog engine."""

from __future__ import annotations

import pytest

from hoglab.engine import (
    FixedDice,
    boar_brawl,
    is_sus,
    next_prime,
    play,
    sus_fuss,
    take_turn,
    turn_score_from_roll,
)


class TestSowSad:
    def test_no_ones_sums(self):
        assert turn_score_from_roll([3, 4, 5]) == 12

    def test_single_one_collapses_to_one(self):
        assert turn_score_from_roll([1, 5, 6]) == 1

    def test_all_ones(self):
        assert turn_score_from_roll([1, 1, 1]) == 1

    def test_one_at_end(self):
        assert turn_score_from_roll([5, 6, 1]) == 1

    def test_empty_rolls_sum_is_zero(self):
        # take_turn handles num_rolls=0 separately via Boar Brawl,
        # but the pure helper should still behave like sum.
        assert turn_score_from_roll([]) == 0


class TestBoarBrawl:
    def test_pure_digit_difference(self):
        # opp_tens = 4, my_ones = 1 → 3 * 3 = 9
        assert boar_brawl(11, 42) == 9

    def test_floors_to_one(self):
        # opp_tens = 0, my_ones = 0 → 3 * 0 = 0 → max with 1
        assert boar_brawl(0, 0) == 1

    def test_no_negative_distance(self):
        # |2 - 7| = 5, * 3 = 15
        assert boar_brawl(7, 25) == 15

    def test_uses_tens_of_opponent_and_ones_of_self(self):
        # my_ones of 53 is 3, opp_tens of 87 is 8 → 3 * 5 = 15
        assert boar_brawl(53, 87) == 15


class TestSusFuss:
    @pytest.mark.parametrize(
        "n, expected",
        [
            (0, 0),  # 0 factors, not sus
            (1, 1),  # 1 factor, not sus
            (2, 2),  # prime, 2 factors
            (3, 3),  # prime
            (4, 5),  # factors {1,2,4} → 3 → next prime 5
            (6, 7),  # factors {1,2,3,6} → 4 → 7
            (8, 11),  # factors {1,2,4,8} → 4 → 11
            (9, 11),  # factors {1,3,9} → 3 → 11
            (10, 11),  # 4 factors → 11
            (25, 29),  # {1,5,25} → 3 → 29
            (95, 97),  # {1,5,19,95} → 4 → 97
            (100, 100),  # 9 factors, not sus
            (97, 97),  # prime, not sus
        ],
    )
    def test_table(self, n, expected):
        assert sus_fuss(n) == expected

    def test_is_sus_matches_table(self):
        assert is_sus(4) and is_sus(6) and is_sus(9)
        assert not is_sus(7) and not is_sus(12) and not is_sus(0)

    def test_next_prime(self):
        assert next_prime(4) == 5
        assert next_prime(7) == 11
        assert next_prime(100) == 101


class TestTakeTurn:
    def test_boar_brawl_path_ignores_dice(self):
        dice = FixedDice([])  # would error if called
        # opp 25 → tens 2; me 11 → ones 1; diff 1 * 3 = 3
        assert take_turn(0, 11, 25, dice) == 3

    def test_sow_sad_collapses(self):
        dice = FixedDice([4, 1, 6])
        assert take_turn(3, 0, 0, dice) == 1

    def test_normal_sum(self):
        dice = FixedDice([2, 3, 4])
        assert take_turn(3, 0, 0, dice) == 9

    def test_invalid_num_rolls(self):
        with pytest.raises(ValueError):
            take_turn(-1, 0, 0, FixedDice([]))
        with pytest.raises(ValueError):
            take_turn(11, 0, 0, FixedDice([]))


class TestPlay:
    def test_play_terminates(self):
        # Both players always roll 4 dice; outcomes alternate 5s and 6s.
        dice = FixedDice([5, 6] * 1000)
        result = play(lambda s, o: 4, lambda s, o: 4, dice=dice)
        assert result.score0 >= 100 or result.score1 >= 100

    def test_play_returns_game_result(self):
        dice = FixedDice([6] * 200)
        result = play(lambda s, o: 4, lambda s, o: 4, dice=dice)
        assert result.score0 + result.score1 > 0
        assert result.turns > 0

    def test_sus_fuss_applied(self):
        # Roll 1 die producing a 4 → score becomes 4 → sus_fuss → 5.
        dice = FixedDice([4, 4, 4, 4])
        result = play(lambda s, o: 1, lambda s, o: 1, dice=dice, goal=5)
        # First player rolls 4 → 4 (sus) → 5 → wins immediately
        assert result.score0 == 5
        assert result.turns == 1
