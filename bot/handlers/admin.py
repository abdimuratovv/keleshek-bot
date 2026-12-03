"""/natijalar: summary + Excel export for admins (ADMIN_IDS)."""
from datetime import datetime, timezone

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, Message

from bot.content import Content
from bot.db import Repo
from bot.excel import build_results_workbook, results_filename
from bot.handlers.common import IsAdmin, IsRegistered, txt
from bot.render import render_admin_summary


async def cmd_results(message: Message, repo: Repo, content: Content) -> None:
    users = await repo.all_users()
    attempts = await repo.all_attempts()
    if not attempts:
        await message.answer(txt(content, "admin_no_results"))
        return
    await message.answer(render_admin_summary(content, users, attempts))
    data = build_results_workbook(content, users, attempts)
    filename = results_filename(datetime.now(timezone.utc))
    await message.answer_document(BufferedInputFile(data, filename=filename),
                                  caption=txt(content, "admin_file_caption"))


def router() -> Router:
    r = Router(name="admin")
    # non-admins don't match and fall through to the normal fallback (main menu)
    r.message.register(cmd_results, Command("natijalar"), IsAdmin(), IsRegistered())
    return r
