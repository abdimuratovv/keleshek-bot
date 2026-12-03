"""Callback data and inline keyboards (pure builders, no Bot calls)."""
from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.content import MODULE_IDS
from bot.session import option_letter


class MenuCB(CallbackData, prefix="m"):
    action: str  # a module id, "results", "about" or "home"


class AnswerCB(CallbackData, prefix="a"):
    module: str
    run: str
    q: int
    opt: int


class NextCB(CallbackData, prefix="n"):
    module: str
    run: str
    q: int


def _btn(text: str, data: CallbackData) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data.pack())


def _menu_row(texts: dict[str, str]) -> list[InlineKeyboardButton]:
    return [_btn(texts["btn_main_menu"], MenuCB(action="home"))]


def main_menu_kb(texts: dict[str, str]) -> InlineKeyboardMarkup:
    rows = [[_btn(texts[f"btn_{m}"], MenuCB(action=m))] for m in MODULE_IDS]
    rows.append([_btn(texts["btn_my_results"], MenuCB(action="results"))])
    rows.append([_btn(texts["btn_about"], MenuCB(action="about"))])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def letters_kb(texts: dict[str, str], module: str, run: str, q: int, n: int) -> InlineKeyboardMarkup:
    letters = [_btn(option_letter(i), AnswerCB(module=module, run=run, q=q, opt=i))
               for i in range(n)]
    return InlineKeyboardMarkup(inline_keyboard=[letters, _menu_row(texts)])


def scale_kb(texts: dict[str, str], module: str, run: str, q: int,
             labels: list[str]) -> InlineKeyboardMarkup:
    rows = [[_btn(label, AnswerCB(module=module, run=run, q=q, opt=i))]
            for i, label in enumerate(labels)]
    rows.append(_menu_row(texts))
    return InlineKeyboardMarkup(inline_keyboard=rows)


def next_kb(texts: dict[str, str], module: str, run: str, q: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(texts["btn_next"], NextCB(module=module, run=run, q=q))],
        _menu_row(texts),
    ])


def result_kb(texts: dict[str, str], module: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(texts["btn_retry"], MenuCB(action=module))],
        _menu_row(texts),
    ])


def my_results_kb(texts: dict[str, str], missing: list[str]) -> InlineKeyboardMarkup:
    rows = [[_btn(texts[f"btn_{m}"], MenuCB(action=m))] for m in missing]
    rows.append(_menu_row(texts))
    return InlineKeyboardMarkup(inline_keyboard=rows)


def home_kb(texts: dict[str, str]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[_menu_row(texts)])
