import json
import re
from pathlib import Path
from string import Formatter

from bot.content import REQUIRED_TEXTS, load_content

CONTENT = Path(__file__).parent.parent / "content"

DISCLAIMER = ("Bul test diagnoz emes, tek ózińdi jaqsıraq túsiniwge járdem beredi. "
              "Soraw bolsa, mektep psixologına múrájat et.")


def test_real_content_valid():
    load_content(CONTENT)


def test_disclaimer_exact():
    assert load_content(CONTENT).confidence.disclaimer.startswith("Bul test diagnoz emes")
    assert load_content(CONTENT).confidence.disclaimer == DISCLAIMER


def test_four_reverse_statements():
    assert sum(s.reverse for s in load_content(CONTENT).confidence.statements) == 4


def test_spec_exact_strings():
    c = load_content(CONTENT)
    t = c.texts
    assert t["btn_career"] == "🧭 Saǵan qaysı jónelis say?"
    assert t["btn_confidence"] == "💪 Ózińe isenim"
    assert t["btn_quiz"] == "🧠 Viktorina"
    assert t["btn_story"] == "🎮 Keleshektegi bir kún"
    assert t["btn_my_results"] == "📊 Meniń nátiyjelerim"
    assert t["btn_about"] == "ℹ️ Bot haqqında"
    assert t["btn_main_menu"] == "🏠 Bas menyu"
    assert t["btn_retry"] == "🔁 Qaytadan"
    assert t["btn_next"] == "Keyingi ➡️"
    assert "Bul soraw eskirdi" in t["stale"]
    assert "Ele tapsırılmaǵan" in t["not_taken"]
    assert "Ele nátiyje joq" in t["admin_no_results"]
    assert "{current}/{total}" in t["progress"]
    assert "Nurgalieva Zulfiya" in t["about"]
    assert [s.label for s in c.confidence.scale] == [
        "Tolıq kelisemen", "Kelisemen", "Kelispeymen", "Pútkilley kelispeymen"]
    assert "Durıs yamasa nadurıs juwap joq" in c.confidence.intro
    assert {d: c.career.directions[d].name for d in c.career.direction_order} == {
        "languages": "Shet tillerin úyreniw",
        "mobilography": "Mobilografiya",
        "confectionery": "Kondıter tarawı",
        "advertising": "Reklama jónelisi",
        "ai": "Jasalma intellekt",
        "business": "Jeke biznes",
    }


def test_levels():
    c = load_content(CONTENT)
    assert [(lv.key, lv.min, lv.max, lv.title) for lv in c.confidence.levels] == [
        ("level_1", 10, 22, "Isenimińdi bekkemlew waqtı"),
        ("level_2", 23, 31, "Jaqsı tiykar"),
        ("level_3", 32, 40, "Joqarı isenim"),
    ]
    assert [(lv.key, lv.min, lv.max) for lv in c.quiz.levels] == [
        ("quiz_low", 0, 4), ("quiz_mid", 5, 7), ("quiz_high", 8, 10)]


def test_career_positions_are_mixed():
    c = load_content(CONTENT)
    for pos in range(4):
        assert len({q.options[pos].direction for q in c.career.questions}) >= 4


def _all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _all_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _all_strings(v)


def test_latin_script_only():
    for path in CONTENT.glob("*.json"):
        cyrillic = re.search("[\u0400-\u04ff]", path.read_text(encoding="utf-8"))
        assert not cyrillic, (path.name, cyrillic and cyrillic.group())


def test_plain_text_and_placeholders():
    for path in CONTENT.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        for s in _all_strings(data):
            assert not re.search(r"<[a-zA-Z/]", s), (path.name, s)
    texts = load_content(CONTENT).texts
    for key, value in texts.items():
        found = {n for _, n, _, _ in Formatter().parse(value) if n is not None}
        assert found == REQUIRED_TEXTS.get(key, set()), key
    for path in ("career.json", "confidence.json", "quiz.json", "story.json"):
        for s in _all_strings(json.loads((CONTENT / path).read_text(encoding="utf-8"))):
            assert "{" not in s and "}" not in s, (path, s)
