"""All message texts (pure; every content string and user name is HTML-escaped)."""
from collections import Counter
from html import escape
from typing import Mapping, Sequence

from bot.content import CONFIDENCE_RANGE, MODULE_IDS, Content
from bot.db import Attempt
from bot.scoring import score_bar
from bot.session import RunState, option_letter, total_questions
from bot.timeutil import fmt_local


def _b(text: str) -> str:
    return f"<b>{escape(text)}</b>"


def _options(options: Sequence[str]) -> str:
    return "\n".join(f"{option_letter(i)}) {escape(o)}" for i, o in enumerate(options))


def _bullets(items: Sequence[str]) -> str:
    return "\n".join(f"• {escape(i)}" for i in items)


# ------------------------------------------------------------------ questions

def _question_body(content: Content, module: str, index: int) -> str:
    if module == "career":
        q = content.career.questions[index]
        return f"{_b(q.text)}\n\n{_options([o.text for o in q.options])}"
    if module == "confidence":
        return _b(content.confidence.statements[index].text)
    if module == "quiz":
        q = content.quiz.questions[index]
        return f"{_b(q.text)}\n\n{_options(q.options)}"
    scene = content.story.scenes[index]
    return f"{_b(scene.text)}\n\n{_options([o.text for o in scene.options])}"


def render_question(content: Content, state: RunState) -> str:
    module = content.module(state.module)
    progress = content.texts["progress"].format(current=state.index + 1,
                                                total=total_questions(content, state.module))
    parts = []
    if state.index == 0:
        parts.append(f"{_b(module.title)}\n{escape(module.intro)}")
    parts.append(f"{escape(progress)}\n{_question_body(content, state.module, state.index)}")
    return "\n\n".join(parts)


def render_quiz_feedback(content: Content, q: int, chosen: int) -> str:
    question = content.quiz.questions[q]
    t = content.texts
    verdict = t["correct"] if chosen == question.correct else t["incorrect"]
    answer = f"{option_letter(question.correct)}) {question.options[question.correct]}"
    return (f"{_b(question.text)}\n\n"
            f"{escape(option_letter(chosen))}) {escape(question.options[chosen])}\n\n"
            f"{escape(verdict)}\n"
            f"{escape(t['correct_answer'].format(answer=answer))}\n\n"
            f"{escape(question.explanation)}")


def render_story_reaction(content: Content, q: int, chosen: int) -> str:
    scene = content.story.scenes[q]
    option = scene.options[chosen]
    return (f"{_b(scene.text)}\n\n"
            f"{escape(option_letter(chosen))}) {escape(option.text)}\n\n"
            f"{escape(option.reaction)}")


# -------------------------------------------------------------------- results

def _top_directions(content: Content, result_key: str, scores: Mapping[str, int]) -> list[str]:
    if result_key != "wide":
        return result_key.split("+")
    best = max(scores.values())
    tied = [k for k in content.career.direction_order if scores.get(k) == best]
    return tied[:3]


def _direction_card(content: Content, key: str) -> str:
    d = content.career.directions[key]
    return (f"{_b(d.name)}\n{escape(d.description)}\n\n{escape(d.strengths)}\n"
            f"{_bullets(d.steps)}\n\n{escape(d.inspiration)}")


def _render_career(content: Content, result_key: str, details: Mapping) -> str:
    scores = details["scores"]
    parts = []
    if result_key == "wide":
        wide = content.career.wide
        parts.append(f"{_b(wide.title)}\n{escape(wide.text)}")
    parts += [_direction_card(content, k) for k in _top_directions(content, result_key, scores)]
    bars = "\n".join(f"{score_bar(scores[k])} {scores[k]} {escape(content.career.directions[k].name)}"
                     for k in content.career.direction_order)
    parts.append(f"{_b(content.texts['scores_title'])}\n{bars}")
    return "\n\n".join(parts)


def _render_levelled(content: Content, module: str, result_key: str, headline: str | None,
                     with_tips: bool, disclaimer: str | None) -> str:
    level = next(lv for lv in content.module(module).levels if lv.key == result_key)
    parts = []
    if headline:
        parts.append(_b(headline))
    parts.append(f"{_b(level.title)}\n{escape(level.text)}")
    if with_tips and level.tips:
        parts.append(_bullets(level.tips))
    if disclaimer:
        parts.append(f"<i>{escape(disclaimer)}</i>")
    return "\n\n".join(parts)


def _render_story(content: Content, result_key: str, details: Mapping) -> str:
    t = content.texts
    trait = content.story.traits[result_key]
    parts = [f"{escape(t['primary_trait'])} {_b(trait.name)}\n{escape(trait.description)}"]
    names = ", ".join(escape(content.career.directions[d].name) for d in trait.directions)
    parts.append(f"{_b(t['trait_directions'])}\n{names}")
    parts.append(_bullets(trait.tips))
    secondary = details.get("secondary")
    if secondary:
        parts.append(f"{escape(t['secondary_trait'])} {_b(content.story.traits[secondary].name)}")
    return "\n\n".join(parts)


def render_result(content: Content, module: str, result_key: str, score: int | None,
                  details: Mapping) -> str:
    if module == "career":
        return _render_career(content, result_key, details)
    if module == "confidence":
        return _render_levelled(content, module, result_key, None, True,
                                content.confidence.disclaimer)
    if module == "quiz":
        total = len(content.quiz.questions)
        return _render_levelled(content, module, result_key,
                                f"{details['correct']}/{total}", False, None)
    if module == "story":
        return _render_story(content, result_key, details)
    raise KeyError(module)


def result_title(content: Content, module: str, result_key: str) -> str:
    """Plain (unescaped) result name; escape at the point of use. A key that is no longer in
    the content (renamed after attempts were stored) is shown as is instead of failing."""
    if module == "career":
        if result_key == "wide":
            return content.career.wide.title
        directions = content.career.directions
        return ", ".join(directions[k].name if k in directions else k
                         for k in result_key.split("+"))
    if module == "story":
        trait = content.story.traits.get(result_key)
        return trait.name if trait else result_key
    return next((lv.title for lv in content.module(module).levels if lv.key == result_key),
                result_key)


def _score_text(content: Content, module: str, score: int | None) -> str | None:
    if score is None:
        return None
    if module == "quiz":
        return f"{score}/{len(content.quiz.questions)}"
    if module == "confidence":
        return f"{score}/{CONFIDENCE_RANGE[1]}"
    return None


def render_my_results(content: Content, latest: Mapping[str, Attempt]) -> str:
    t = content.texts
    blocks = [_b(t["my_results_title"])]
    for module_id in MODULE_IDS:
        attempt = latest.get(module_id)
        title = _b(content.module(module_id).title)
        if attempt is None:
            blocks.append(f"{title}\n{escape(t['not_taken'])}")
            continue
        lines = [title, escape(result_title(content, module_id, attempt.result_key))]
        score = _score_text(content, module_id, attempt.score)
        if score:
            lines.append(escape(score))
        lines.append(escape(t["taken_at"].format(date=fmt_local(attempt.finished_at))))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def render_admin_summary(content: Content, users: Sequence, attempts: Sequence[Attempt]) -> str:
    t = content.texts
    lines = [_b(t["admin_summary_title"]), "", escape(t["admin_users"].format(count=len(users)))]
    if not attempts:
        return "\n".join(lines + ["", escape(t["admin_no_results"])])

    per_module = Counter(a.module for a in attempts)
    lines.append("")
    for module_id in MODULE_IDS:
        lines.append(escape(t["admin_module_line"].format(
            module=content.module(module_id).title, count=per_module[module_id])))

    career = Counter()
    for a in attempts:
        if a.module == "career":
            career.update([a.result_key] if a.result_key == "wide" else a.result_key.split("+"))
    lines.append("")
    for key in content.career.direction_order:
        lines.append(escape(t["admin_career_line"].format(
            name=content.career.directions[key].name, count=career[key])))
    lines.append(escape(t["admin_career_line"].format(
        name=content.career.wide.title, count=career["wide"])))

    quiz_scores = [a.score for a in attempts if a.module == "quiz" and a.score is not None]
    if quiz_scores:
        avg = f"{sum(quiz_scores) / len(quiz_scores):.1f}"
        lines += ["", escape(t["admin_quiz_avg"].format(avg=avg))]

    levels = Counter(a.result_key for a in attempts if a.module == "confidence")
    lines.append("")
    for lv in content.confidence.levels:
        lines.append(escape(t["admin_confidence_line"].format(title=lv.title, count=levels[lv.key])))
    return "\n".join(lines)
