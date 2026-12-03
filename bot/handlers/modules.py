"""The shared runner for all four modules (questions, answers, "next", result)."""
import logging
from typing import Literal

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from bot.content import Content
from bot.db import Repo
from bot.handlers.common import (IsRegistered, ModuleRun, safe_answer, send_main_menu_to,
                                 show, txt)
from bot.keyboards import AnswerCB, NextCB, letters_kb, next_kb, result_kb, scale_kb
from bot.render import render_question, render_quiz_feedback, render_result, render_story_reaction
from bot.session import (RunState, answer_value, apply_answer, apply_next, classify,
                         compute_result, is_complete, new_run, total_questions)

log = logging.getLogger(__name__)

Verdict = Literal["ok", "duplicate", "stale"]


def option_count(content: Content, module: str, index: int) -> int:
    if module == "career":
        return len(content.career.questions[index].options)
    if module == "confidence":
        return len(content.confidence.scale)
    if module == "quiz":
        return len(content.quiz.questions[index].options)
    if module == "story":
        return len(content.story.scenes[index].options)
    raise KeyError(module)


def answer_verdict(content: Content, state: RunState | None, cb: AnswerCB) -> Verdict:
    """`classify` plus range checks: a forged/out-of-range option, or any answer to an
    already finished run, is ignored."""
    verdict = classify(state, cb.module, cb.run, cb.q, "answer")
    if verdict != "ok":
        return verdict
    if is_complete(state, total_questions(content, state.module)):
        return "duplicate"
    if not 0 <= cb.opt < option_count(content, state.module, state.index):
        return "duplicate"
    return "ok"


def question_view(content: Content, run: RunState) -> tuple[str, InlineKeyboardMarkup]:
    texts = content.texts
    if run.module == "confidence":
        labels = [s.label for s in content.confidence.scale]
        kb = scale_kb(texts, run.module, run.run_id, run.index, labels)
    else:
        n = option_count(content, run.module, run.index)
        kb = letters_kb(texts, run.module, run.run_id, run.index, n)
    return render_question(content, run), kb


async def start_module(callback: CallbackQuery, state: FSMContext, content: Content,
                       module: str) -> None:
    run = new_run(module)
    await state.set_state(ModuleRun.active)
    await state.set_data({"run": run.to_dict()})
    await show(callback, *question_view(content, run))


async def _stale(callback: CallbackQuery, content: Content) -> None:
    # the state has already been cleared by the caller (before any I/O)
    await safe_answer(callback, content.texts["stale"], show_alert=True)
    await send_main_menu_to(callback, content)


async def _write_run(state: FSMContext, content: Content, run: RunState) -> bool:
    """Store the advanced run; returns True if it is now complete.

    A finished run is kept in the data (with no FSM state) instead of being cleared, so a
    late double tap on the last button of that run classifies as "duplicate", not "stale".
    """
    if is_complete(run, total_questions(content, run.module)):
        await state.set_state(None)
        await state.set_data({"run": run.to_dict()})
        return True
    await state.update_data(run=run.to_dict())
    return False


async def _finish(callback: CallbackQuery, repo: Repo, content: Content, run: RunState) -> None:
    result_key, score, details = compute_result(content, run)
    try:
        await repo.save_attempt(callback.from_user.id, run.module, result_key, score, details)
    except Exception:
        # the user still sees the result; only the stored attempt is missing
        log.exception("save_attempt failed for %s/%s", callback.from_user.id, run.module)
    await show(callback, render_result(content, run.module, result_key, score, details),
               result_kb(content.texts, run.module))


async def on_answer(callback: CallbackQuery, callback_data: AnswerCB, state: FSMContext,
                    repo: Repo, content: Content) -> None:
    # R4: read -> classify -> apply -> write state with no I/O await in between.
    # aiogram handles updates concurrently, and MemoryStorage calls never yield, so this
    # block is atomic: a fast double tap sees the already-advanced state ("duplicate").
    # Telegram/DB calls only happen after the state is written.
    run = RunState.from_dict((await state.get_data()).get("run"))
    verdict = answer_verdict(content, run, callback_data)
    if verdict == "stale":
        await state.clear()
        await _stale(callback, content)
        return
    if verdict == "duplicate":
        await safe_answer(callback)
        return
    # pure lookup (no await): career stores the direction key, story the trait key
    value = answer_value(content, run.module, run.index, callback_data.opt)
    run = apply_answer(run, value)
    complete = await _write_run(state, content, run)
    # --- state written; I/O from here on ---
    await safe_answer(callback)  # answer first, so a failing edit/DB call can't leave a spinner
    texts, q = content.texts, run.index
    if run.awaiting_next and run.module == "quiz":
        await show(callback, render_quiz_feedback(content, q, callback_data.opt),
                   next_kb(texts, run.module, run.run_id, q))
    elif run.awaiting_next and run.module == "story":
        await show(callback, render_story_reaction(content, q, callback_data.opt),
                   next_kb(texts, run.module, run.run_id, q))
    elif complete:
        await _finish(callback, repo, content, run)
    else:
        await show(callback, *question_view(content, run))


async def on_next(callback: CallbackQuery, callback_data: NextCB, state: FSMContext,
                  repo: Repo, content: Content) -> None:
    # R4: same atomic read -> classify -> apply -> write block as in on_answer.
    run = RunState.from_dict((await state.get_data()).get("run"))
    verdict = classify(run, callback_data.module, callback_data.run, callback_data.q, "next")
    if verdict == "stale":
        await state.clear()
        await _stale(callback, content)
        return
    if verdict == "duplicate":
        await safe_answer(callback)
        return
    run = apply_next(run)
    complete = await _write_run(state, content, run)
    # --- state written; I/O from here on ---
    await safe_answer(callback)
    if complete:
        await _finish(callback, repo, content, run)
    else:
        await show(callback, *question_view(content, run))


async def text_during_run(message: Message, content: Content) -> None:
    await message.answer(txt(content, "use_buttons"))


def _not_command(message: Message) -> bool:
    # commands (/menu, unknown ones) must reach the menu router / fallback
    return not (message.text or "").startswith("/")


def router() -> Router:
    r = Router(name="modules")
    r.callback_query.register(on_answer, AnswerCB.filter(), IsRegistered())
    r.callback_query.register(on_next, NextCB.filter(), IsRegistered())
    r.message.register(text_during_run, ModuleRun.active, _not_command, IsRegistered())
    return r
