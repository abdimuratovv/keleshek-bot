"""Entrypoint: polling (local) or webhook + GET /health (Render)."""
from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import async_sessionmaker

from bot.config import ConfigError, Settings, load_settings
from bot.content import Content, ContentError, load_content
from bot.db import Repo, init_db, make_engine
from bot.handlers import build_router

log = logging.getLogger("bot")

WEBHOOK_PATH = "/webhook"


def build_dispatcher(settings: Settings, repo: Repo, content: Content) -> Dispatcher:
    # MemoryStorage + default event isolation: handler atomicity relies on state access never yielding.
    dp = Dispatcher(storage=MemoryStorage())
    dp["settings"] = settings
    dp["repo"] = repo
    dp["content"] = content
    dp.include_router(build_router())
    return dp


async def health(_request: web.Request) -> web.Response:
    return web.Response(text="OK")


def create_web_app(bot: Bot, dp: Dispatcher, webhook_secret: str) -> web.Application:
    app = web.Application()
    app.router.add_get("/health", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=webhook_secret).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    return app


async def run_polling(settings: Settings, bot: Bot, dp: Dispatcher) -> None:
    await bot.delete_webhook()
    log.info("polling rejimi ishga tushdi")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


async def run_webhook(settings: Settings, bot: Bot, dp: Dispatcher) -> None:
    """Serve inside the caller's event loop (the DB pool is bound to it)."""
    assert settings.webhook_secret and settings.base_url
    app = create_web_app(bot, dp, settings.webhook_secret)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await bot.set_webhook(
            f"{settings.base_url}{WEBHOOK_PATH}",
            secret_token=settings.webhook_secret,
            allowed_updates=dp.resolve_used_update_types(),
        )
        await web.TCPSite(runner, host="0.0.0.0", port=settings.port).start()
        log.info("webhook rejimi ishga tushdi, port %s", settings.port)
        stop = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, stop.set)
            except NotImplementedError:  # Windows
                pass
        await stop.wait()
    finally:
        await runner.cleanup()


async def _serve(settings: Settings, content: Content) -> None:
    engine = make_engine(settings.database_url)
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    try:
        await init_db(engine)
        repo = Repo(async_sessionmaker(engine, expire_on_commit=False))
        dp = build_dispatcher(settings, repo, content)
        await bot.set_my_commands([
            BotCommand(command="start", description=content.texts["cmd_start_desc"]),
            BotCommand(command="menu", description=content.texts["cmd_menu_desc"]),
        ])
        if settings.bot_mode == "webhook":
            await run_webhook(settings, bot, dp)
        else:
            await run_polling(settings, bot, dp)
    finally:
        await bot.session.close()
        await engine.dispose()


def main() -> None:
    logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load_dotenv()
    try:
        settings = load_settings(os.environ)
        content = load_content(Path("content"))
    except ConfigError as e:
        log.error("Sozlamalar xatosi: %s", e)
        sys.exit(1)
    except ContentError as e:
        log.error("Kontent xatosi:\n%s", "\n".join(e.errors))
        sys.exit(1)
    try:
        asyncio.run(_serve(settings, content))
    except KeyboardInterrupt:
        log.info("to'xtatildi")
