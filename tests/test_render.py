from html import escape
from dataclasses import replace
from datetime import datetime, timezone
from itertools import combinations
from types import SimpleNamespace

from bot.db import Attempt
from bot.keyboards import (MenuCB, home_kb, letters_kb, main_menu_kb, my_results_kb, next_kb,
                           result_kb, scale_kb)
from bot.render import (render_admin_summary, render_my_results, render_question,
                        render_quiz_feedback, render_result, render_story_reaction,
                        result_title)
from bot.session import RunState, new_run

LIMIT = 4096
TOTALS = {"career": 12, "confidence": 10, "quiz": 10, "story": 6}


def _state(module, index):
    s = new_run(module)
    s.index = index
    return s


def _attempt(module, key, score, details=None, when=None):
    return Attempt(tg_id=1, module=module, result_key=key, score=score, details=details or {},
                   finished_at=when or datetime(2026, 12, 3, 20, 30, tzinfo=timezone.utc))


def test_all_questions_fit(real_content):
    for module, total in TOTALS.items():
        for i in range(total):
            assert len(render_question(real_content, _state(module, i))) <= LIMIT, (module, i)


def test_all_results_fit(real_content):
    c = real_content
    order = c.career.direction_order
    scores = {k: 0 for k in order}
    keys = [(k,) for k in order] + list(combinations(order, 2)) + list(combinations(order, 3))
    for combo in keys:
        text = render_result(c, "career", "+".join(combo), 4, {"scores": scores, "answers": []})
        assert len(text) <= LIMIT, combo
    wide_scores = {k: 3 for k in order}
    wide = render_result(c, "career", "wide", 3, {"scores": wide_scores, "answers": []})
    assert len(wide) <= LIMIT and escape(c.career.wide.text) in wide
    for lv in c.confidence.levels:
        assert len(render_result(c, "confidence", lv.key, lv.min, {"total": lv.min})) <= LIMIT
    for lv in c.quiz.levels:
        assert len(render_result(c, "quiz", lv.key, lv.min, {"correct": lv.min})) <= LIMIT
    for t in c.story.trait_order:
        for sec in [None] + [x for x in c.story.trait_order if x != t]:
            text = render_result(c, "story", t, 3, {"scores": {}, "secondary": sec})
            assert len(text) <= LIMIT


def test_career_result_has_six_bars(real_content):
    order = real_content.career.direction_order
    scores = dict(zip(order, [5, 3, 1, 0, 2, 1]))
    text = render_result(real_content, "career", order[0], 5, {"scores": scores})
    assert real_content.texts["scores_title"] in text
    assert text.count("🟪") == sum(scores.values())
    assert text.count("⬜") == 6 * 8 - sum(scores.values())


def test_quiz_result_shows_fraction(real_content):
    text = render_result(real_content, "quiz", "quiz_mid", 6, {"correct": 6})
    assert "6/10" in text


def test_story_result_primary_and_secondary(real_content):
    c = real_content
    text = render_result(c, "story", "leader", 3, {"secondary": "helper"})
    assert c.texts["trait_directions"] in text
    assert c.texts["primary_trait"] in text and c.texts["secondary_trait"] in text
    assert c.story.traits["helper"].name in text
    plain = render_result(c, "story", "leader", 3, {"secondary": None})
    assert c.texts["secondary_trait"] not in plain


def test_admin_summary_counts(real_content):
    c = real_content
    users = [SimpleNamespace(tg_id=1), SimpleNamespace(tg_id=2)]
    attempts = [
        _attempt("career", "ai", 6), _attempt("career", "ai+business", 4),
        _attempt("quiz", "quiz_mid", 6), _attempt("quiz", "quiz_high", 9),
        _attempt("confidence", "level_2", 28),
    ]
    text = render_admin_summary(c, users, attempts)
    t = c.texts
    assert t["admin_users"].format(count=2) in text
    assert t["admin_career_line"].format(name=c.career.directions["ai"].name, count=2) in text
    assert t["admin_career_line"].format(name=c.career.directions["business"].name, count=1) in text
    assert t["admin_career_line"].format(name=c.career.directions["languages"].name, count=0) in text
    assert t["admin_quiz_avg"].format(avg="7.5") in text
    title = next(lv.title for lv in c.confidence.levels if lv.key == "level_2")
    assert t["admin_confidence_line"].format(title=title, count=1) in text
    assert t["admin_module_line"].format(module=c.career.title, count=2) in text


def test_admin_summary_counts_wide_separately(real_content):
    c = real_content
    text = render_admin_summary(c, [SimpleNamespace()], [_attempt("career", "wide", 3)])
    assert c.texts["admin_career_line"].format(name=c.career.wide.title, count=1) in text
    assert c.texts["admin_career_line"].format(name=c.career.directions["ai"].name, count=0) in text


def test_admin_summary_empty(real_content):
    text = render_admin_summary(real_content, [], [])
    assert real_content.texts["admin_no_results"] in text


def test_my_results_escapes_title(real_content):
    c = real_content
    level = c.quiz.levels[1]
    evil = replace(c.quiz, levels=[lv if lv is not level else replace(lv, title="A <b>&")
                                   for lv in c.quiz.levels])
    text = render_my_results(replace(c, quiz=evil), {"quiz": _attempt("quiz", level.key, 6)})
    assert "A &lt;b&gt;&amp;" in text and "A <b>&" not in text


def test_progress_shown(real_content):
    text = render_question(real_content, _state("career", 2))
    assert real_content.texts["progress"].format(current=3, total=12) in text


def test_first_question_has_intro_only_first(real_content):
    c = real_content
    first = render_question(c, _state("quiz", 0))
    assert escape(c.quiz.title) in first and escape(c.quiz.intro) in first
    assert c.quiz.title not in render_question(c, _state("quiz", 1))


def test_options_listed_with_letters(real_content):
    text = render_question(real_content, _state("career", 0))
    for letter in "ABCD":
        assert f"{letter}) " in text
    story = render_question(real_content, _state("story", 0))
    assert "C) " in story and "D) " not in story


def test_my_results_marks_missing(real_content):
    c = real_content
    text = render_my_results(c, {"quiz": _attempt("quiz", "quiz_mid", 6)})
    assert text.count(c.texts["not_taken"]) == 3
    assert "6/10" in text and "04.12.2026 01:30" in text


def test_result_title_tie(real_content):
    c = real_content
    expected = f"{c.career.directions['ai'].name}, {c.career.directions['business'].name}"
    assert result_title(c, "career", "ai+business") == expected
    assert result_title(c, "career", "wide") == c.career.wide.title


def test_result_title_unknown_key_falls_back_to_raw_key(real_content):
    # a key renamed in content after attempts were stored must not break results/Excel
    c = real_content
    assert result_title(c, "confidence", "level_9") == "level_9"
    assert result_title(c, "quiz", "quiz_old") == "quiz_old"
    assert result_title(c, "story", "dreamer") == "dreamer"
    assert result_title(c, "career", "robotics") == "robotics"
    assert result_title(c, "career", "ai+robotics") == f"{c.career.directions['ai'].name}, robotics"


def test_my_results_with_unknown_keys(real_content):
    text = render_my_results(real_content, {"quiz": _attempt("quiz", "quiz_<old>", 6),
                                            "story": _attempt("story", "dreamer", 3)})
    assert "quiz_&lt;old&gt;" in text and "dreamer" in text


def test_quiz_feedback(real_content):
    q = real_content.quiz.questions[0]
    ok = render_quiz_feedback(real_content, 0, q.correct)
    bad = render_quiz_feedback(real_content, 0, (q.correct + 1) % 4)
    assert real_content.texts["correct"] in ok and real_content.texts["incorrect"] in bad
    assert real_content.texts["incorrect"] not in ok
    assert real_content.texts["correct_answer"].split("{")[0] in bad


def test_story_reaction_uses_chosen_reaction(real_content):
    opt = real_content.story.scenes[1].options[2]
    assert opt.reaction in render_story_reaction(real_content, 1, 2)


# ---------------------------------------------------------------- keyboards

def _rows(kb):
    return [[b.text for b in row] for row in kb.inline_keyboard]


def test_letters_kb_single_row_then_menu(real_content):
    t = real_content.texts
    kb = letters_kb(t, "career", "abc123", 0, 4)
    assert _rows(kb) == [["A", "B", "C", "D"], [t["btn_main_menu"]]]
    assert kb.inline_keyboard[-1][0].callback_data == MenuCB(action="home").pack()
    assert _rows(letters_kb(t, "story", "abc123", 0, 3))[0] == ["A", "B", "C"]


def test_scale_kb_one_per_row(real_content):
    t = real_content.texts
    labels = [s.label for s in real_content.confidence.scale]
    kb = scale_kb(t, "confidence", "abc123", 4, labels)
    assert _rows(kb) == [[lb] for lb in labels] + [[t["btn_main_menu"]]]
    assert kb.inline_keyboard[1][0].callback_data == "a:confidence:abc123:4:1"


def test_other_keyboards(real_content):
    t = real_content.texts
    assert kb_actions(main_menu_kb(t)) == ["career", "confidence", "quiz", "story", "results", "about"]
    assert _rows(next_kb(t, "quiz", "abc123", 0))[0] == [t["btn_next"]]
    assert _rows(next_kb(t, "quiz", "abc123", 0))[-1] == [t["btn_main_menu"]]
    res = result_kb(t, "quiz")
    assert _rows(res) == [[t["btn_retry"]], [t["btn_main_menu"]]]
    assert kb_actions(res) == ["quiz", "home"]
    assert kb_actions(my_results_kb(t, ["quiz", "story"])) == ["quiz", "story", "home"]
    assert kb_actions(home_kb(t)) == ["home"]


def kb_actions(kb):
    return [MenuCB.unpack(b.callback_data).action for row in kb.inline_keyboard for b in row]
