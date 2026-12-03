import pytest

from bot.scoring import (
    Level, career_result, confidence_total, level_for, score_bar, story_result,
)

ORDER = ["languages", "mobilography", "confectionery", "advertising", "ai", "business"]


def test_career_single_winner():
    r = career_result(["ai"] * 5 + ["business"] * 4 + ["languages"] * 3, ORDER)
    assert r.top == ["ai"] and r.result_key == "ai" and r.score == 5 and not r.wide
    assert r.scores["confectionery"] == 0 and set(r.scores) == set(ORDER)


def test_career_tie_two_in_content_order():
    r = career_result(["business"] * 4 + ["ai"] * 4 + ["languages"] * 4, ORDER)
    assert r.top == ["languages", "ai", "business"] and r.result_key == "languages+ai+business"


def test_career_tie_two_key():
    r = career_result(["business"] * 5 + ["ai"] * 5 + ["languages"] * 2, ORDER)
    assert r.result_key == "ai+business"


def test_career_more_than_three_tied_is_wide():
    r = career_result(["languages", "mobilography", "confectionery", "advertising"] * 3, ORDER)
    assert r.wide and r.result_key == "wide" and r.top == ["languages", "mobilography", "confectionery"]


def test_confidence_reverse():
    assert confidence_total([4, 4, 1, 1], [False, True, False, True]) == 4 + 1 + 1 + 4


def test_level_bounds():
    levels = [Level("level_1", 10, 22), Level("level_2", 23, 31), Level("level_3", 32, 40)]
    assert level_for(22, levels).key == "level_1" and level_for(23, levels).key == "level_2"
    assert level_for(40, levels).key == "level_3"
    with pytest.raises(ValueError):
        level_for(41, levels)


TRAITS = ["leader", "creator", "researcher", "helper"]


def test_story_primary_secondary():
    r = story_result(["creator", "leader", "creator", "leader", "helper", "researcher"], TRAITS)
    assert r.primary == "leader" and r.secondary == "creator" and r.score == 2


def test_story_no_tie():
    assert story_result(["helper"] * 4 + ["leader"] * 2, TRAITS).secondary is None


def test_score_bar():
    assert score_bar(3) == "🟪🟪🟪⬜⬜⬜⬜⬜"
