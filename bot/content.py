"""Content model, loading and validation (no aiogram, no DB).

All user-facing text lives in ``content/*.json``. ``load_content`` reads every
file, validates everything and raises one ``ContentError`` listing all problems,
each as ``<file>: <path>: <reason>``.
"""
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from string import Formatter
from typing import Any

DIRECTIONS = ("languages", "mobilography", "confectionery", "advertising", "ai", "business")
TRAITS = ("leader", "creator", "researcher", "helper")
MODULE_IDS = ("career", "confidence", "quiz", "story")

MAX_MESSAGE_CHARS = 3500
EXCEL_SHEET_NAME_MAX = 31
EXCEL_SHEET_FORBIDDEN = "[]:*?/\\"

CAREER_QUESTIONS = 12
CAREER_OPTIONS = 4
DIRECTION_REPEATS = 8
DIRECTION_STEPS = 3
CONFIDENCE_STATEMENTS = 10
CONFIDENCE_TIPS = 3
CONFIDENCE_SCALE_VALUES = [4, 3, 2, 1]
CONFIDENCE_RANGE = (10, 40)
QUIZ_QUESTIONS = 10
QUIZ_OPTIONS = 4
QUIZ_RANGE = (0, 10)
LEVEL_COUNT = 3
STORY_SCENES = 6
STORY_OPTIONS = 3
TRAIT_TIPS = 2
TRAIT_REPEATS = (4, 5)

REQUIRED_TEXTS: dict[str, set[str]] = {
    "welcome": set(),
    "ask_first_name": set(),
    "ask_last_name": set(),
    "invalid_name": set(),
    "registered": {"first_name"},
    "welcome_back": {"first_name"},
    "main_menu_title": set(),
    "btn_career": set(),
    "btn_confidence": set(),
    "btn_quiz": set(),
    "btn_story": set(),
    "btn_my_results": set(),
    "btn_about": set(),
    "btn_main_menu": set(),
    "btn_retry": set(),
    "btn_next": set(),
    "progress": {"current", "total"},
    "stale": set(),
    "use_buttons": set(),
    "correct": set(),
    "incorrect": set(),
    "correct_answer": {"answer"},
    "my_results_title": set(),
    "not_taken": set(),
    "taken_at": {"date"},
    "about": set(),
    "scores_title": set(),
    "primary_trait": set(),
    "trait_directions": set(),
    "secondary_trait": set(),
    "cmd_start_desc": set(),
    "cmd_menu_desc": set(),
    "admin_summary_title": set(),
    "admin_users": {"count"},
    "admin_module_line": {"module", "count"},
    "admin_career_line": {"name", "count"},
    "admin_quiz_avg": {"avg"},
    "admin_confidence_line": {"title", "count"},
    "admin_no_results": set(),
    "admin_file_caption": set(),
    "xlsx_sheet_users": set(),
    "xlsx_sheet_career": set(),
    "xlsx_sheet_confidence": set(),
    "xlsx_sheet_quiz": set(),
    "xlsx_sheet_story": set(),
    "xlsx_col_first_name": set(),
    "xlsx_col_last_name": set(),
    "xlsx_col_username": set(),
    "xlsx_col_registered": set(),
    "xlsx_col_modules": set(),
    "xlsx_col_datetime": set(),
    "xlsx_col_result": set(),
    "xlsx_col_score": set(),
}

CONTENT_FILES = ("texts", "career", "confidence", "quiz", "story")


class ContentError(Exception):
    """Raised with every validation problem, one ``file: path: reason`` per line."""

    def __init__(self, errors: list[str]):
        self.errors = list(errors)
        super().__init__("\n".join(self.errors))


# ---------------------------------------------------------------- dataclasses

@dataclass(frozen=True)
class DirectionContent:
    name: str
    description: str
    strengths: str
    steps: list[str]
    inspiration: str


@dataclass(frozen=True)
class CareerOption:
    text: str
    direction: str


@dataclass(frozen=True)
class CareerQuestion:
    text: str
    options: list[CareerOption]


@dataclass(frozen=True)
class WideContent:
    title: str
    text: str


@dataclass(frozen=True)
class CareerContent:
    title: str
    intro: str
    directions: dict[str, DirectionContent]
    direction_order: list[str]
    wide: WideContent
    questions: list[CareerQuestion]


@dataclass(frozen=True)
class LevelContent:
    key: str
    min: int
    max: int
    title: str
    text: str
    tips: list[str]


@dataclass(frozen=True)
class ScaleOption:
    label: str
    value: int


@dataclass(frozen=True)
class Statement:
    text: str
    reverse: bool


@dataclass(frozen=True)
class ConfidenceContent:
    title: str
    intro: str
    disclaimer: str
    scale: list[ScaleOption]
    statements: list[Statement]
    levels: list[LevelContent]


@dataclass(frozen=True)
class QuizQuestion:
    text: str
    options: list[str]
    correct: int
    explanation: str


@dataclass(frozen=True)
class QuizContent:
    title: str
    intro: str
    questions: list[QuizQuestion]
    levels: list[LevelContent]


@dataclass(frozen=True)
class TraitContent:
    name: str
    description: str
    directions: list[str]
    tips: list[str]


@dataclass(frozen=True)
class StoryOption:
    text: str
    trait: str
    reaction: str


@dataclass(frozen=True)
class StoryScene:
    text: str
    options: list[StoryOption]


@dataclass(frozen=True)
class StoryContent:
    title: str
    intro: str
    traits: dict[str, TraitContent]
    trait_order: list[str]
    scenes: list[StoryScene]


@dataclass(frozen=True)
class Content:
    texts: dict[str, str]
    career: CareerContent
    confidence: ConfidenceContent
    quiz: QuizContent
    story: StoryContent

    def module(self, module_id: str) -> Any:
        if module_id not in MODULE_IDS:
            raise KeyError(module_id)
        return getattr(self, module_id)


# ------------------------------------------------------------------ helpers

class _Ctx:
    def __init__(self, file: str, errors: list[str]):
        self.file = file
        self.errors = errors

    def err(self, path: str, reason: str) -> None:
        self.errors.append(f"{self.file}: {path or '$'}: {reason}")


def _join(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def _obj(ctx: _Ctx, value: Any, path: str) -> dict:
    if isinstance(value, dict):
        return value
    ctx.err(path, "must be an object")
    return {}


def _text(ctx: _Ctx, d: dict, key: str, path: str) -> str:
    value = d.get(key)
    p = _join(path, key)
    if not isinstance(value, str):
        ctx.err(p, "missing or not a string")
        return ""
    if not value.strip():
        ctx.err(p, "must not be empty")
        return ""
    return value


def _items(ctx: _Ctx, d: dict, key: str, path: str, count: int) -> list:
    value = d.get(key)
    p = _join(path, key)
    if not isinstance(value, list):
        ctx.err(p, "missing or not a list")
        return []
    if len(value) != count:
        ctx.err(p, f"expected {count} items, got {len(value)}")
    return value


def _str_list(ctx: _Ctx, d: dict, key: str, path: str, count: int) -> list[str]:
    result = []
    for i, v in enumerate(_items(ctx, d, key, path, count)):
        p = f"{_join(path, key)}[{i}]"
        if not isinstance(v, str) or not v.strip():
            ctx.err(p, "must be a non-empty string")
            result.append("")
        else:
            result.append(v)
    return result


def _int(ctx: _Ctx, d: dict, key: str, path: str) -> int:
    value = d.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        ctx.err(_join(path, key), "missing or not an integer")
        return 0
    return value


def _check_len(ctx: _Ctx, path: str, parts: list[str]) -> None:
    total = sum(len(p) for p in parts)
    if total > MAX_MESSAGE_CHARS:
        ctx.err(path, f"message is {total} characters, limit {MAX_MESSAGE_CHARS}")


def _parse_levels(ctx: _Ctx, d: dict, lo: int, hi: int, tips: int | None) -> list[LevelContent]:
    levels: list[LevelContent] = []
    for i, raw in enumerate(_items(ctx, d, "levels", "", LEVEL_COUNT)):
        p = f"levels[{i}]"
        ld = _obj(ctx, raw, p)
        levels.append(LevelContent(
            key=_text(ctx, ld, "key", p),
            min=_int(ctx, ld, "min", p),
            max=_int(ctx, ld, "max", p),
            title=_text(ctx, ld, "title", p),
            text=_text(ctx, ld, "text", p),
            tips=_str_list(ctx, ld, "tips", p, tips) if tips is not None else [],
        ))
    keys = [lv.key for lv in levels]
    if len(set(keys)) != len(keys):
        ctx.err("levels", "duplicate level keys")
    for i, lv in enumerate(levels):
        if lv.min > lv.max:
            ctx.err(f"levels[{i}]", f"min {lv.min} is greater than max {lv.max}")
    if levels:
        expected = lo
        for i, lv in enumerate(levels):
            if lv.min != expected:
                kind = "gap" if lv.min > expected else "overlap"
                ctx.err("levels", f"{kind} at levels[{i}]: starts at {lv.min}, expected {expected}")
            expected = lv.max + 1
        if levels[-1].max != hi:
            ctx.err("levels", f"must end at {hi}, ends at {levels[-1].max}")
    return levels


# ------------------------------------------------------------------- parsers

def _parse_texts(ctx: _Ctx, raw: Any) -> dict[str, str]:
    d = _obj(ctx, raw, "")
    for key, placeholders in REQUIRED_TEXTS.items():
        value = d.get(key)
        if value is None:
            ctx.err(key, "missing required text")
            continue
        if not isinstance(value, str) or not value.strip():
            ctx.err(key, "must be a non-empty string")
            continue
        found = _check_placeholders(ctx, key, value, placeholders)
        if found is None:
            continue
        for name in sorted(placeholders - found):
            ctx.err(key, f"missing placeholder {{{name}}}")
        if key.startswith("xlsx_sheet_"):
            _check_sheet_name(ctx, key, value)
    return {k: v for k, v in d.items() if isinstance(v, str)}


def _check_placeholders(ctx: _Ctx, key: str, value: str, allowed: set[str]) -> set[str] | None:
    """Every placeholder must be a plain ``{name}`` from ``allowed`` (anything else fails at
    ``str.format`` time). Returns the names found, or None if the string can't be parsed."""
    try:
        fields = [(name, spec, conv) for _, name, spec, conv in Formatter().parse(value)
                  if name is not None]
    except ValueError as e:
        ctx.err(key, f"invalid format string: {e}")
        return None
    found = set()
    for name, spec, conv in fields:
        if name == "" or name.isdigit():
            ctx.err(key, "positional placeholder {} is not allowed; use a named one")
        elif not name.isidentifier() or spec or conv:
            ctx.err(key, f"placeholder must be a plain {{name}}, got {{{name}"
                         f"{'!' + conv if conv else ''}{':' + spec if spec else ''}}}")
        elif name not in allowed:
            ctx.err(key, f"unknown placeholder {{{name}}}")
        else:
            found.add(name)
    return found


def _check_sheet_name(ctx: _Ctx, key: str, value: str) -> None:
    if len(value) > EXCEL_SHEET_NAME_MAX:
        ctx.err(key, f"Excel sheet name is {len(value)} characters, limit {EXCEL_SHEET_NAME_MAX}")
    bad = sorted({c for c in value if c in EXCEL_SHEET_FORBIDDEN})
    if bad:
        ctx.err(key, f"Excel sheet name must not contain {' '.join(bad)}")


def _parse_career(ctx: _Ctx, raw: Any) -> CareerContent:
    d = _obj(ctx, raw, "")
    title, intro = _text(ctx, d, "title", ""), _text(ctx, d, "intro", "")

    directions: dict[str, DirectionContent] = {}
    draw = _obj(ctx, d.get("directions"), "directions")
    if set(draw) != set(DIRECTIONS):
        ctx.err("directions", f"keys must be exactly {', '.join(DIRECTIONS)}")
    for key, v in draw.items():
        p = f"directions.{key}"
        dd = _obj(ctx, v, p)
        directions[key] = DirectionContent(
            name=_text(ctx, dd, "name", p),
            description=_text(ctx, dd, "description", p),
            strengths=_text(ctx, dd, "strengths", p),
            steps=_str_list(ctx, dd, "steps", p, DIRECTION_STEPS),
            inspiration=_text(ctx, dd, "inspiration", p),
        )

    wd = _obj(ctx, d.get("wide"), "wide")
    wide = WideContent(_text(ctx, wd, "title", "wide"), _text(ctx, wd, "text", "wide"))

    questions: list[CareerQuestion] = []
    counts: Counter[str] = Counter()
    for qi, qraw in enumerate(_items(ctx, d, "questions", "", CAREER_QUESTIONS)):
        qp = f"questions[{qi}]"
        qd = _obj(ctx, qraw, qp)
        options = []
        for oi, oraw in enumerate(_items(ctx, qd, "options", qp, CAREER_OPTIONS)):
            op = f"{qp}.options[{oi}]"
            od = _obj(ctx, oraw, op)
            direction = _text(ctx, od, "direction", op)
            if direction and direction not in directions:
                ctx.err(f"{op}.direction", f"unknown direction '{direction}'")
            elif direction:
                counts[direction] += 1
            options.append(CareerOption(_text(ctx, od, "text", op), direction))
        used = [o.direction for o in options if o.direction in directions]
        if len(set(used)) != len(used):
            ctx.err(qp, "a direction is repeated within the question")
        question = CareerQuestion(_text(ctx, qd, "text", qp), options)
        _check_len(ctx, qp, [question.text] + [o.text for o in options])
        questions.append(question)
    for key in directions:
        if counts[key] != DIRECTION_REPEATS:
            ctx.err("questions", f"direction '{key}' appears {counts[key]} times, "
                                 f"expected {DIRECTION_REPEATS}")
    return CareerContent(title, intro, directions, list(draw), wide, questions)


def _parse_confidence(ctx: _Ctx, raw: Any) -> ConfidenceContent:
    d = _obj(ctx, raw, "")
    title, intro = _text(ctx, d, "title", ""), _text(ctx, d, "intro", "")
    disclaimer = _text(ctx, d, "disclaimer", "")

    scale = []
    for i, sraw in enumerate(_items(ctx, d, "scale", "", len(CONFIDENCE_SCALE_VALUES))):
        p = f"scale[{i}]"
        sd = _obj(ctx, sraw, p)
        scale.append(ScaleOption(_text(ctx, sd, "label", p), _int(ctx, sd, "value", p)))
    if [s.value for s in scale] != CONFIDENCE_SCALE_VALUES:
        ctx.err("scale", f"values must be exactly {CONFIDENCE_SCALE_VALUES} in this order")

    statements = []
    for i, sraw in enumerate(_items(ctx, d, "statements", "", CONFIDENCE_STATEMENTS)):
        p = f"statements[{i}]"
        sd = _obj(ctx, sraw, p)
        reverse = sd.get("reverse")
        if not isinstance(reverse, bool):
            ctx.err(f"{p}.reverse", "missing or not a boolean")
            reverse = False
        st = Statement(_text(ctx, sd, "text", p), reverse)
        _check_len(ctx, p, [st.text] + [s.label for s in scale])
        statements.append(st)

    levels = _parse_levels(ctx, d, *CONFIDENCE_RANGE, tips=CONFIDENCE_TIPS)
    return ConfidenceContent(title, intro, disclaimer, scale, statements, levels)


def _parse_quiz(ctx: _Ctx, raw: Any) -> QuizContent:
    d = _obj(ctx, raw, "")
    title, intro = _text(ctx, d, "title", ""), _text(ctx, d, "intro", "")
    questions = []
    for i, qraw in enumerate(_items(ctx, d, "questions", "", QUIZ_QUESTIONS)):
        p = f"questions[{i}]"
        qd = _obj(ctx, qraw, p)
        options = _str_list(ctx, qd, "options", p, QUIZ_OPTIONS)
        correct = qd.get("correct")
        if isinstance(correct, bool) or not isinstance(correct, int) \
                or not 0 <= correct < QUIZ_OPTIONS:
            ctx.err(f"{p}.correct", f"must be an integer 0..{QUIZ_OPTIONS - 1}")
            correct = 0
        q = QuizQuestion(_text(ctx, qd, "text", p), options, correct,
                         _text(ctx, qd, "explanation", p))
        _check_len(ctx, p, [q.text] + options)
        questions.append(q)
    levels = _parse_levels(ctx, d, *QUIZ_RANGE, tips=None)
    return QuizContent(title, intro, questions, levels)


def _parse_story(ctx: _Ctx, raw: Any) -> StoryContent:
    d = _obj(ctx, raw, "")
    title, intro = _text(ctx, d, "title", ""), _text(ctx, d, "intro", "")

    traits: dict[str, TraitContent] = {}
    traw = _obj(ctx, d.get("traits"), "traits")
    if set(traw) != set(TRAITS):
        ctx.err("traits", f"keys must be exactly {', '.join(TRAITS)}")
    for key, v in traw.items():
        p = f"traits.{key}"
        td = _obj(ctx, v, p)
        dirs = _str_list(ctx, td, "directions", p, len(_items_or_empty(td, "directions")))
        for i, dk in enumerate(dirs):
            if dk not in DIRECTIONS:
                ctx.err(f"{p}.directions[{i}]", f"unknown direction '{dk}'")
        if not dirs:
            ctx.err(f"{p}.directions", "must not be empty")
        traits[key] = TraitContent(
            name=_text(ctx, td, "name", p),
            description=_text(ctx, td, "description", p),
            directions=dirs,
            tips=_str_list(ctx, td, "tips", p, TRAIT_TIPS),
        )

    order = _str_list(ctx, d, "trait_order", "", len(TRAITS))
    if sorted(order) != sorted(TRAITS):
        ctx.err("trait_order", f"must be a permutation of {', '.join(TRAITS)}")

    scenes = []
    counts: Counter[str] = Counter()
    for si, sraw in enumerate(_items(ctx, d, "scenes", "", STORY_SCENES)):
        sp = f"scenes[{si}]"
        sd = _obj(ctx, sraw, sp)
        options = []
        for oi, oraw in enumerate(_items(ctx, sd, "options", sp, STORY_OPTIONS)):
            op = f"{sp}.options[{oi}]"
            od = _obj(ctx, oraw, op)
            trait = _text(ctx, od, "trait", op)
            if trait and trait not in TRAITS:
                ctx.err(f"{op}.trait", f"unknown trait '{trait}'")
            elif trait:
                counts[trait] += 1
            options.append(StoryOption(_text(ctx, od, "text", op), trait,
                                       _text(ctx, od, "reaction", op)))
        used = [o.trait for o in options if o.trait in TRAITS]
        if len(set(used)) != len(used):
            ctx.err(sp, "a trait is repeated within the scene")
        scene = StoryScene(_text(ctx, sd, "text", sp), options)
        _check_len(ctx, sp, [scene.text] + [o.text for o in options])
        scenes.append(scene)
    for key in TRAITS:
        if counts[key] not in TRAIT_REPEATS:
            ctx.err("scenes", f"trait '{key}' appears {counts[key]} times, "
                              f"expected {' or '.join(map(str, TRAIT_REPEATS))}")
    return StoryContent(title, intro, traits, order, scenes)


def _items_or_empty(d: dict, key: str) -> list:
    value = d.get(key)
    return value if isinstance(value, list) else []


# -------------------------------------------------------------------- loader

def load_content(directory: Path) -> Content:
    directory = Path(directory)
    errors: list[str] = []
    parsed: dict[str, Any] = {}
    parsers = {
        "texts": _parse_texts,
        "career": _parse_career,
        "confidence": _parse_confidence,
        "quiz": _parse_quiz,
        "story": _parse_story,
    }
    for name in CONTENT_FILES:
        filename = f"{name}.json"
        path = directory / filename
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            errors.append(f"{filename}: $: file not found")
            continue
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            errors.append(f"{filename}: $: invalid JSON: {e}")
            continue
        except OSError as e:
            errors.append(f"{filename}: $: cannot read file: {e}")
            continue
        parsed[name] = parsers[name](_Ctx(filename, errors), raw)
    if errors:
        raise ContentError(errors)
    return Content(**parsed)
