"""/start and first-/last-name registration."""
from aiogram import Bot, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.content import Content
from bot.db import Repo
from bot.handlers.common import Registration, send_main_menu, txt
from bot.names import normalize_name


async def start_registration(bot: Bot, chat_id: int, state: FSMContext,
                             content: Content) -> None:
    await state.clear()
    await state.set_state(Registration.first_name)
    await bot.send_message(chat_id, txt(content, "welcome"))
    await bot.send_message(chat_id, txt(content, "ask_first_name"))


async def cmd_start(message: Message, state: FSMContext, repo: Repo, content: Content) -> None:
    await state.clear()
    user = await repo.get_user(message.from_user.id)
    if user is None:
        await start_registration(message.bot, message.chat.id, state, content)
        return
    await message.answer(txt(content, "welcome_back", first_name=user.first_name))
    await send_main_menu(message, content)


async def got_first_name(message: Message, state: FSMContext, content: Content) -> None:
    name = normalize_name(message.text or "")
    if name is None:
        await message.answer(txt(content, "invalid_name"))
        return
    await state.update_data(first_name=name)
    await state.set_state(Registration.last_name)
    await message.answer(txt(content, "ask_last_name"))


async def got_last_name(message: Message, state: FSMContext, repo: Repo, content: Content) -> None:
    last_name = normalize_name(message.text or "")
    if last_name is None:
        await message.answer(txt(content, "invalid_name"))
        return
    first_name = (await state.get_data()).get("first_name")
    if not first_name:  # state lost mid-registration: ask again from the start
        await start_registration(message.bot, message.chat.id, state, content)
        return
    # clear before the DB call: a concurrent duplicate last-name message then no longer
    # matches Registration.last_name, so create_user can't race with itself
    await state.clear()
    user = message.from_user
    await repo.create_user(user.id, first_name, last_name, username=user.username)
    await message.answer(txt(content, "registered", first_name=first_name))
    await send_main_menu(message, content)


def router() -> Router:
    r = Router(name="registration")
    r.message.register(cmd_start, CommandStart())
    r.message.register(got_first_name, Registration.first_name)
    r.message.register(got_last_name, Registration.last_name)
    return r
