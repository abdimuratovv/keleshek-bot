"""Run-state machine for a test in progress (pure, no aiogram)."""
import secrets
from dataclasses import asdict, dataclass, field, replace
from typing import Any, Literal

from bot.content import Content
from bot.scoring import career_result, confidence_total, level_for, story_result

# quiz/story show feedback after an answer and wait for "next"
_WAITS_FOR_NEXT = ("quiz", "story")


@dataclass
class RunState:
    module: str
    run_id: str
    index: int = 0
    answers: list = field(default_factory=list)
    awaiting_next: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict | None) -> "RunState | None":
        if not isinstance(d, dict):
            return None
        module, run_id = d.get("module"), d.get("run_id")
        index, answers = d.get("index", 0), d.get("answers", [])
        awaiting = d.get("awaiting_next", False)
        if (not isinstance(module, str) or not isinstance(run_id, str)
                or isinstance(index, bool) or not isinstance(index, int)
                or not isinstance(answers, list) or not isinstance(awaiting, bool)):
            return None
        return cls(module=module, run_id=run_id, index=index, answers=list(answers),
                   awaiting_next=awaiting)


def option_letter(i: int) -> str:
    """A, B, C, ... for option index i (shared by messages and keyboards)."""
    return chr(ord("A") + i)


def total_questions(content: Content, module: str) -> int:
    return {"career": len(content.career.questions),
            "confidence": len(content.confidence.statements),
            "quiz": len(content.quiz.questions),
            "story": len(content.story.scenes)}[module]


def new_run(module: str) -> RunState:
    return RunState(module=module, run_id=secrets.token_hex(3))


def classify(state: RunState | None, module: str, run_id: str, q: int,
             kind: Literal["answer", "next"]) -> Literal["ok", "duplicate", "stale"]:
    if state is None or state.module != module or state.run_id != run_id:
        return "stale"
    if q != state.index:
        return "duplicate"
    if (kind == "answer") == state.awaiting_next:
        return "duplicate"
    return "ok"


def answer_value(content: Content, module: str, index: int, opt: int) -> Any:
    """What a tapped option stores in ``answers``: the direction key (career), the trait key
    (story), or the option index itself (confidence, quiz) — as ``compute_result`` expects."""
    if module == "career":
        return content.career.questions[index].options[opt].direction
    if module == "story":
        return content.story.scenes[index].options[opt].trait
    if module in ("confidence", "quiz"):
        return opt
    raise KeyError(module)


def apply_answer(state: RunState, value: Any) -> RunState:
    answers = [*state.answers, value]
    if state.module in _WAITS_FOR_NEXT:
        return replace(state, answers=answers, awaiting_next=True)
    return replace(state, answers=answers, index=state.index + 1)


def apply_next(state: RunState) -> RunState:
    return replace(state, index=state.index + 1, awaiting_next=False)


def is_complete(state: RunState, total: int) -> bool:
    return state.index >= total


def compute_result(content: Content, state: RunState) -> tuple[str, int | None, dict]:
    answers = list(state.answers)
    if state.module == "career":
        res = career_result(answers, content.career.direction_order)
        return res.result_key, res.score, {"scores": res.scores, "answers": answers}
    if state.module == "confidence":
        c = content.confidence
        values = [c.scale[i].value for i in answers]
        total = confidence_total(values, [s.reverse for s in c.statements])
        return level_for(total, c.levels).key, total, {"answers": answers, "total": total}
    if state.module == "quiz":
        q = content.quiz
        correct = sum(1 for a, qq in zip(answers, q.questions) if a == qq.correct)
        return level_for(correct, q.levels).key, correct, {"answers": answers, "correct": correct}
    if state.module == "story":
        res = story_result(answers, content.story.trait_order)
        return res.primary, res.score, {"scores": res.scores, "answers": answers,
                                        "secondary": res.secondary}
    raise KeyError(state.module)
