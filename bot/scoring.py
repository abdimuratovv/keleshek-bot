"""Pure scoring helpers (no aiogram, no DB)."""
from collections import Counter
from dataclasses import dataclass
from typing import Protocol, Sequence, TypeVar


class LevelLike(Protocol):
    key: str
    min: int
    max: int


@dataclass(frozen=True)
class Level:
    key: str
    min: int
    max: int


T = TypeVar("T", bound=LevelLike)


def level_for(score: int, levels: Sequence[T]) -> T:
    for level in levels:
        if level.min <= score <= level.max:
            return level
    raise ValueError(f"no level for score {score}")


def _tally(answers: Sequence[str], order: Sequence[str]) -> dict[str, int]:
    counts = Counter(answers)
    return {key: counts.get(key, 0) for key in order}


@dataclass(frozen=True)
class CareerResult:
    scores: dict[str, int]
    top: list[str]
    wide: bool

    @property
    def result_key(self) -> str:
        if self.wide:
            return "wide"
        return "+".join(self.top)

    @property
    def score(self) -> int:
        return max(self.scores.values())


def career_result(answers: Sequence[str], direction_order: Sequence[str]) -> CareerResult:
    scores = _tally(answers, direction_order)
    best = max(scores.values())
    tied = [key for key in direction_order if scores[key] == best]
    return CareerResult(scores=scores, top=tied[:3], wide=len(tied) > 3)


def confidence_total(values: Sequence[int], reverse: Sequence[bool]) -> int:
    return sum(5 - v if rev else v for v, rev in zip(values, reverse, strict=True))


@dataclass(frozen=True)
class StoryResult:
    scores: dict[str, int]
    primary: str
    secondary: str | None

    @property
    def score(self) -> int:
        return self.scores[self.primary]


def story_result(answers: Sequence[str], trait_order: Sequence[str]) -> StoryResult:
    scores = _tally(answers, trait_order)
    best = max(scores.values())
    tied = [key for key in trait_order if scores[key] == best]
    return StoryResult(
        scores=scores,
        primary=tied[0],
        secondary=tied[1] if len(tied) > 1 else None,
    )


def score_bar(score: int, max_score: int = 8) -> str:
    return "🟪" * score + "⬜" * (max_score - score)
