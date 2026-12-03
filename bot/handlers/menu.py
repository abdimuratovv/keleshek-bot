"""Main menu, "about", "my results" and the catch-all fallbacks."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.content import MODULE_IDS, Content
from bot.db import Repo, User
from bot.handlers.common import (IsRegistered, main_menu, safe_answer, send_main_menu, show,
                                 txt)
from bot.handlers.modules import start_module
from bot.handlers.registration import start_registration
from bot.keyboards import MenuCB, home_kb, my_results_kb
from bot.render import render_my_results

MENU_ACTIONS = {*MODULE_IDS, "home", "about", "results"}


async def cmd_menu(message: Message, state: FSMContext, content: Content) -> None:
    await state.clear()
    await send_main_menu(message, content)


async def on_menu(callback: CallbackQuery, callback_data: MenuCB, state: FSMContext,
                  repo: Repo, content: Content, user: User) -> None:
    action = callback_data.action
    if action in MODULE_IDS:
        await start_module(callback, state, content, action)
    elif action == "about":
        await show(callback, txt(content, "about"), home_kb(content.texts))
    elif action == "results":
        latest = await repo.latest_attempts(user.tg_id)
        missing = [m for m in MODULE_IDS if m not in latest]
        await show(callback, render_my_results(content, latest),
                   my_results_kb(content.texts, missing))
    else:  # "home": leaving a module drops the unfinished run
        await state.clear()
        await show(callback, *main_menu(content))
    await safe_answer(callback)


async def fallback_message(message: Message, state: FSMContext, repo: Repo,
                           content: Content) -> None:
    if message.from_user is None:
        return
    if await repo.get_user(message.from_user.id) is None:
        await start_registration(message.bot, message.chat.id, state, content)
        return
    await state.clear()
    await send_main_menu(message, content)


async def fallback_callback(callback: CallbackQuery, state: FSMContext, repo: Repo,
                            content: Content) -> None:
    await safe_answer(callback)
    if await repo.get_user(callback.from_user.id) is None:
        await start_registration(callback.bot, callback.from_user.id, state, content)
        return
    await state.clear()
    await show(callback, *main_menu(content))


def router() -> Router:
    r = Router(name="menu")
    r.message.register(cmd_menu, Command("menu"), IsRegistered())
    r.callback_query.register(on_menu, MenuCB.filter(F.action.in_(MENU_ACTIONS)), IsRegistered())
    # catch-alls: must stay the last handlers of the last router
    r.message.register(fallback_message)
    r.callback_query.register(fallback_callback)
    return r
