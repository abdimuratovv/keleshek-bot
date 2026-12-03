from bot.keyboards import AnswerCB, NextCB, MenuCB
from bot.session import (RunState, answer_value, apply_answer, apply_next, classify,
                         compute_result, is_complete, new_run, option_letter, total_questions)


def test_duplicate_tap_is_ignored():
    s = new_run("career")
    assert classify(s, "career", s.run_id, 0, "answer") == "ok"
    s = apply_answer(s, "ai")
    assert classify(s, "career", s.run_id, 0, "answer") == "duplicate"
    assert s.answers == ["ai"] and s.index == 1


def test_no_state_is_stale():
    assert classify(None, "quiz", "abc123", 0, "answer") == "stale"


def test_other_run_is_stale():
    s = new_run("quiz")
    assert classify(s, "quiz", "zzzzzz", 0, "answer") == "stale"


def test_other_module_is_stale():
    s = new_run("quiz")
    assert classify(s, "story", s.run_id, 0, "answer") == "stale"


def test_quiz_requires_next_before_answer():
    s = apply_answer(new_run("quiz"), 2)
    assert classify(s, "quiz", s.run_id, 0, "answer") == "duplicate"
    assert classify(s, "quiz", s.run_id, 0, "next") == "ok"
    assert apply_next(s).index == 1


def test_next_without_answer_is_duplicate():
    s = new_run("story")
    assert classify(s, "story", s.run_id, 0, "next") == "duplicate"


def test_next_twice_is_duplicate():
    s = apply_next(apply_answer(new_run("story"), "leader"))
    assert s.index == 1 and not s.awaiting_next
    assert classify(s, "story", s.run_id, 0, "next") == "duplicate"


def test_wrong_question_index_is_duplicate():
    s = new_run("career")
    assert classify(s, "career", s.run_id, 3, "answer") == "duplicate"


def test_apply_does_not_mutate_input():
    s = new_run("career")
    apply_answer(s, "ai")
    assert s.answers == [] and s.index == 0


def test_career_and_confidence_advance_immediately():
    for module, value in (("career", "ai"), ("confidence", 1)):
        s = apply_answer(new_run(module), value)
        assert s.index == 1 and not s.awaiting_next


def test_is_complete():
    s = new_run("career")
    assert not is_complete(s, 12)
    s.index = 12
    assert is_complete(s, 12)


def test_roundtrip_dict():
    s = new_run("story")
    assert RunState.from_dict(s.to_dict()) == s
    assert RunState.from_dict(None) is None


def test_from_dict_malformed_returns_none():
    for bad in ({}, {"foo": 1}, {"module": "quiz"}, {"run_id": "abc123"},
                {"module": 1, "run_id": "x"}, {"module": "quiz", "run_id": "x", "index": "2"},
                {"module": "quiz", "run_id": "x", "answers": "ab"}, "junk", [], None):
        assert RunState.from_dict(bad) is None, bad
    assert RunState.from_dict({"module": "quiz", "run_id": "x"}) == RunState("quiz", "x")


def test_total_questions_and_letters(real_content):
    assert [total_questions(real_content, m) for m in ("career", "confidence", "quiz", "story")]         == [12, 10, 10, 6]
    assert [option_letter(i) for i in range(4)] == list("ABCD")


def test_run_ids_are_short_hex():
    assert len(new_run("quiz").run_id) == 6


def test_callback_data_within_64_bytes():
    run = new_run("confidence").run_id
    for packed in (AnswerCB(module="confidence", run=run, q=9, opt=3).pack(),
                   NextCB(module="confidence", run=run, q=9).pack(),
                   MenuCB(action="confidence").pack()):
        assert len(packed.encode()) <= 64


def test_compute_result_confidence(real_content):
    s = new_run("confidence")
    s.answers = [0] * 10
    key, score, details = compute_result(real_content, s)
    assert score == 28 and key == "level_2"
    assert details == {"answers": [0] * 10, "total": 28}


def test_compute_result_quiz_counts_correct(real_content):
    qs = real_content.quiz.questions
    s = new_run("quiz")
    s.answers = [q.correct for q in qs[:6]] + [(q.correct + 1) % 4 for q in qs[6:]]
    key, score, details = compute_result(real_content, s)
    assert score == 6 and details["correct"] == 6 and details["answers"] == s.answers
    assert key == next(lv.key for lv in real_content.quiz.levels if lv.min <= 6 <= lv.max)


def test_compute_result_career_tie(real_content):
    order = real_content.career.direction_order
    s = new_run("career")
    s.answers = [order[0]] * 6 + [order[1]] * 6
    key, score, details = compute_result(real_content, s)
    assert key == f"{order[0]}+{order[1]}" and score == 6
    assert details["scores"][order[0]] == 6 and details["answers"] == s.answers


def test_compute_result_story(real_content):
    s = new_run("story")
    s.answers = ["leader", "leader", "leader", "creator", "creator", "helper"]
    key, score, details = compute_result(real_content, s)
    assert key == "leader" and score == 3
    assert details["secondary"] is None and details["scores"]["creator"] == 2


def test_answer_value_maps_option_index(real_content):
    c = real_content
    career_q = c.career.questions[2]
    story_s = c.story.scenes[3]
    for opt, o in enumerate(career_q.options):
        assert answer_value(c, "career", 2, opt) == o.direction
    for opt, o in enumerate(story_s.options):
        assert answer_value(c, "story", 3, opt) == o.trait
    assert answer_value(c, "confidence", 4, 2) == 2
    assert answer_value(c, "quiz", 5, 3) == 3
