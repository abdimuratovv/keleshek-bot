import json
import shutil
from pathlib import Path

import pytest

from bot.content import (
    REQUIRED_TEXTS,
    Content,
    ContentError,
    LevelContent,
    load_content,
)
from bot.scoring import level_for

FIXTURE = Path(__file__).parent / "fixtures" / "content"


@pytest.fixture
def broken(tmp_path):
    """Return mutate(filename, fn): copy the fixture, apply fn to the parsed JSON, load."""
    directory = tmp_path / "content"
    shutil.copytree(FIXTURE, directory)

    def mutate(filename, fn):
        path = directory / filename
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return load_content(directory)

    return mutate


def test_fixture_loads():
    c = load_content(FIXTURE)
    assert isinstance(c, Content)
    assert len(c.career.questions) == 12
    assert len(c.quiz.questions) == 10
    assert len(c.confidence.statements) == 10
    assert len(c.story.scenes) == 6
    assert c.career.direction_order == [
        "languages", "mobilography", "confectionery", "advertising", "ai", "business"]
    assert c.story.trait_order == ["leader", "creator", "researcher", "helper"]
    assert set(REQUIRED_TEXTS) <= set(c.texts)


def test_module_lookup():
    c = load_content(FIXTURE)
    assert c.module("career") is c.career
    assert c.module("confidence") is c.confidence
    assert c.module("quiz") is c.quiz
    assert c.module("story") is c.story
    with pytest.raises(KeyError):
        c.module("nope")


def test_levels_work_with_level_for():
    c = load_content(FIXTURE)
    assert all(isinstance(lv, LevelContent) for lv in c.confidence.levels)
    assert level_for(22, c.confidence.levels).key == "level_1"
    assert level_for(23, c.confidence.levels).key == "level_2"
    assert level_for(40, c.confidence.levels).key == "level_3"
    assert level_for(0, c.quiz.levels).key == "quiz_low"
    assert c.quiz.levels[0].tips == []


def test_career_direction_balance(broken):
    def swap(d):  # q0 uses 4 of 6 directions; 'ai' is absent there
        d["questions"][0]["options"][0]["direction"] = "ai"

    with pytest.raises(ContentError, match=r"career.json.*8"):
        broken("career.json", swap)


def test_career_unknown_direction(broken):
    def bad(d):
        d["questions"][0]["options"][0]["direction"] = "x"

    with pytest.raises(ContentError,
                       match=r"career.json: questions\[0\]\.options\[0\]\.direction: unknown direction 'x'"):
        broken("career.json", bad)


def test_career_duplicate_direction_in_question(broken):
    def dup(d):
        opts = d["questions"][0]["options"]
        opts[0]["direction"], opts[1]["direction"] = opts[1]["direction"], opts[1]["direction"]

    with pytest.raises(ContentError, match=r"career.json: questions\[0\]: a direction is repeated"):
        broken("career.json", dup)


def test_quiz_correct_out_of_range(broken):
    def bad(d):
        d["questions"][3]["correct"] = 4

    with pytest.raises(ContentError, match=r"quiz.json: questions\[3\]\.correct"):
        broken("quiz.json", bad)


def test_levels_gap(broken):
    def gap(d):
        d["levels"][0]["max"] = 22
        d["levels"][1]["min"] = 24

    with pytest.raises(ContentError, match=r"confidence.json: levels.*gap"):
        broken("confidence.json", gap)


def test_levels_overlap(broken):
    def overlap(d):
        d["levels"][1]["min"] = 22

    with pytest.raises(ContentError, match=r"confidence.json: levels.*overlap"):
        broken("confidence.json", overlap)


def test_levels_must_cover_whole_range(broken):
    def short(d):
        d["levels"][2]["max"] = 39

    with pytest.raises(ContentError, match=r"confidence.json: levels.*must end at 40"):
        broken("confidence.json", short)


def test_story_trait_balance(broken):
    def skew(d):
        # fixture counts are 5,5,4,4 (leader, creator, researcher, helper); make one trait 6
        for scene in d["scenes"]:
            for o in scene["options"]:
                if o["trait"] == "helper":
                    o["trait"] = "leader"
                    return

    with pytest.raises(ContentError, match=r"story.json: scenes: trait 'leader' appears 6 times"):
        broken("story.json", skew)


def test_story_duplicate_trait_in_scene(broken):
    def dup(d):
        opts = d["scenes"][0]["options"]
        opts[1]["trait"] = opts[0]["trait"]

    with pytest.raises(ContentError, match=r"story.json: scenes\[0\]: a trait is repeated"):
        broken("story.json", dup)


def test_story_trait_order_must_be_permutation(broken):
    def bad(d):
        d["trait_order"] = ["leader", "leader", "researcher", "helper"]

    with pytest.raises(ContentError, match=r"story.json: trait_order"):
        broken("story.json", bad)


def test_story_trait_unknown_direction(broken):
    def bad(d):
        d["traits"]["leader"]["directions"] = ["nope"]

    with pytest.raises(ContentError, match=r"story.json: traits\.leader\.directions\[0\]"):
        broken("story.json", bad)


def test_missing_text_key(broken):
    def drop(d):
        del d["welcome_back"]

    with pytest.raises(ContentError, match=r"texts.json: .*welcome_back"):
        broken("texts.json", drop)


def test_missing_placeholder(broken):
    def drop(d):
        d["registered"] = "Registered"

    with pytest.raises(ContentError, match=r"texts.json: registered: missing placeholder \{first_name\}"):
        broken("texts.json", drop)


def test_wrong_counts(broken):
    def career(d):
        d["questions"].pop()

    def quiz(d):
        d["questions"][0]["options"].pop()

    def confidence(d):
        d["statements"].pop()

    with pytest.raises(ContentError, match=r"career.json: questions: expected 12 items, got 11"):
        broken("career.json", career)
    with pytest.raises(ContentError, match=r"quiz.json: questions\[0\]\.options: expected 4 items, got 3"):
        broken("quiz.json", quiz)
    with pytest.raises(ContentError, match=r"confidence.json: statements: expected 10 items, got 9"):
        broken("confidence.json", confidence)


def test_empty_text_field(broken):
    def blank(d):
        d["intro"] = "   "

    with pytest.raises(ContentError, match=r"quiz.json: intro: must not be empty"):
        broken("quiz.json", blank)


def test_message_too_long(broken):
    def long(d):
        d["questions"][0]["text"] = "x" * 3600

    with pytest.raises(ContentError, match=r"quiz.json: questions\[0\]: message is"):
        broken("quiz.json", long)


def test_confidence_scale_values(broken):
    def bad(d):
        d["scale"][0]["value"] = 1

    with pytest.raises(ContentError, match=r"confidence.json: scale"):
        broken("confidence.json", bad)


def test_invalid_json_reports_file(tmp_path):
    directory = tmp_path / "content"
    shutil.copytree(FIXTURE, directory)
    (directory / "quiz.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ContentError, match=r"quiz.json"):
        load_content(directory)


def test_missing_file_reports_file(tmp_path):
    directory = tmp_path / "content"
    shutil.copytree(FIXTURE, directory)
    (directory / "story.json").unlink()
    with pytest.raises(ContentError, match=r"story.json: \$: file not found"):
        load_content(directory)


def test_all_errors_collected_together(tmp_path):
    directory = tmp_path / "content"
    shutil.copytree(FIXTURE, directory)
    (directory / "quiz.json").write_text("{", encoding="utf-8")
    texts = json.loads((directory / "texts.json").read_text(encoding="utf-8"))
    del texts["about"]
    (directory / "texts.json").write_text(json.dumps(texts), encoding="utf-8")
    with pytest.raises(ContentError) as exc:
        load_content(directory)
    assert len(exc.value.errors) == 2
    assert any(e.startswith("quiz.json:") for e in exc.value.errors)
    assert any(e.startswith("texts.json: about:") for e in exc.value.errors)


@pytest.mark.parametrize("value, reason", [
    ("Raxmet, {first_name}! {nick}", r"unknown placeholder \{nick\}"),
    ("Raxmet, {first_name}! {}", r"positional placeholder"),
    ("Raxmet, {first_name}! {0}", r"positional placeholder"),
    ("Raxmet, {first_name.upper}!", r"placeholder must be a plain \{name\}"),
    ("Raxmet, {first_name[0]}!", r"placeholder must be a plain \{name\}"),
    ("Raxmet, {first_name!r}!", r"placeholder must be a plain \{name\}"),
    ("Raxmet, {first_name:>10}!", r"placeholder must be a plain \{name\}"),
])
def test_bad_placeholder_rejected(broken, value, reason):
    def bad(d):
        d["registered"] = value

    with pytest.raises(ContentError, match=rf"texts.json: registered: {reason}"):
        broken("texts.json", bad)


def test_placeholder_in_text_without_placeholders_rejected(broken):
    def bad(d):
        d["about"] = "Bot {name}"

    with pytest.raises(ContentError, match=r"texts.json: about: unknown placeholder \{name\}"):
        broken("texts.json", bad)


def test_unbalanced_brace_rejected(broken):
    def bad(d):
        d["registered"] = "Raxmet, {first_name"

    with pytest.raises(ContentError, match=r"texts.json: registered: invalid format string"):
        broken("texts.json", bad)


def test_sheet_name_too_long(broken):
    def bad(d):
        d["xlsx_sheet_quiz"] = "V" * 32

    with pytest.raises(ContentError,
                       match=r"texts.json: xlsx_sheet_quiz: Excel sheet name is 32 characters, "
                             r"limit 31"):
        broken("texts.json", bad)


@pytest.mark.parametrize("char", list("[]:*?/\\"))
def test_sheet_name_forbidden_character(broken, char):
    def bad(d):
        d["xlsx_sheet_users"] = f"Paydalanıwshılar {char}"

    with pytest.raises(ContentError,
                       match=r"texts.json: xlsx_sheet_users: Excel sheet name must not contain"):
        broken("texts.json", bad)


def test_sheet_name_at_limit_is_ok(broken):
    c = broken("texts.json", lambda d: d.update(xlsx_sheet_story="S" * 31))
    assert c.texts["xlsx_sheet_story"] == "S" * 31
