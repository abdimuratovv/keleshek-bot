"""Helpers shared by all handler routers (filters, message display, main menu)."""
import logging
from html import escape

from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Filter
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, ErrorEvent, InlineKeyboardMarkup, Message

from bot.config import Settings
from bot.content import Content
from bot.db import Repo
from bot.keyboards import main_menu_kb

log = logging.getLogger(__name__)


class Registration(StatesGroup):
    first_name = State()
    last_name = State()


class ModuleRun(StatesGroup):
    active = State()


class IsRegistered(Filter):
    """Passes only for users in the database; hands the `User` to the handler."""

    async def __call__(self, event: Message | CallbackQuery, repo: Repo) -> bool | dict:
        if event.from_user is None:
            return False
        user = await repo.get_user(event.from_user.id)
        return {"user": user} if user is not None else False


class IsAdmin(Filter):
    async def __call__(self, event: Message | CallbackQuery, settings: Settings) -> bool:
        return event.from_user is not None and event.from_user.id in settings.admin_ids


def txt(content: Content, key: str, **kwargs) -> str:
    """A texts.json string, formatted (if kwargs) and HTML-escaped."""
    text = content.texts[key]
    return escape(text.format(**kwargs) if kwargs else text)


def main_menu(content: Content) -> tuple[str, InlineKeyboardMarkup]:
    return txt(content, "main_menu_title"), main_menu_kb(content.texts)


async def send_main_menu(message: Message, content: Content) -> None:
    text, kb = main_menu(content)
    await message.answer(text, reply_markup=kb)


async def send_main_menu_to(callback: CallbackQuery, content: Content) -> None:
    text, kb = main_menu(content)
    await callback.bot.send_message(callback.from_user.id, text, reply_markup=kb)


async def safe_answer(callback: CallbackQuery, *args, **kwargs) -> None:
    """callback.answer() that never aborts a handler: after a cold start Telegram rejects
    old queries ("query is too old"), and the edit/save/menu must still happen."""
    try:
        await callback.answer(*args, **kwargs)
    except TelegramBadRequest as e:
        log.info("answerCallbackQuery failed: %s", e.message)


async def on_error(event: ErrorEvent) -> None:
    """Last resort for any exception (e.g. the DB is down and IsRegistered raised before a
    handler ran): log it and stop the button's loading spinner so the bot doesn't look
    frozen. Returning marks the error as handled."""
    log.error("unhandled error in update %s", event.update.update_id, exc_info=event.exception)
    if event.update.callback_query is not None:
        await safe_answer(event.update.callback_query)


async def show(callback: CallbackQuery, text: str, kb: InlineKeyboardMarkup | None) -> None:
    """Edit the message the button belongs to; send a new one if that is impossible."""
    message = callback.message
    if isinstance(message, Message):  # None / InaccessibleMessage can't be edited
        try:
            await message.edit_text(text, reply_markup=kb)
            return
        except TelegramBadRequest as e:
            if "message is not modified" in e.message:
                return
            log.info("edit_text failed, sending a new message: %s", e.message)
    await callback.bot.send_message(callback.from_user.id, text, reply_markup=kb)
