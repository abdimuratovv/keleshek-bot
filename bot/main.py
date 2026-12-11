"""Entrypoint: polling (local) or webhook + GET /health and GET /ping (Render)."""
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
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from bot.config import ConfigError, Settings, load_settings
from bot.content import Content, ContentError, load_content
from bot.db import Repo, init_db, make_engine
from bot.handlers import build_router

log = logging.getLogger("bot")

WEBHOOK_PATH = "/webhook"
ENGINE_KEY = web.AppKey("engine", AsyncEngine)
PING_DB_TIMEOUT = 5  # seconds; cron-job.org gives up after 30


def build_dispatcher(settings: Settings, repo: Repo, content: Content) -> Dispatcher:
    # MemoryStorage + default event isolation: handler atomicity relies on state access never yielding.
    dp = Dispatcher(storage=MemoryStorage())
    dp["settings"] = settings
    dp["repo"] = repo
    dp["content"] = content
    dp.include_router(build_router())
    return dp


async def health(_request: web.Request) -> web.Response:
    """Render's own health check: no database, just "OK"."""
    return web.Response(text="OK")


async def ping(request: web.Request) -> web.Response:
    """Keep-alive for cron-job.org: wakes Render and runs one tiny query so Supabase
    sees activity. Always a few bytes and status 200, even if the database is down,
    so the pinger keeps the bot awake; database errors go to the log."""
    engine = request.app.get(ENGINE_KEY)
    if engine is None:
        return web.Response(text="ok")
    try:
        async with asyncio.timeout(PING_DB_TIMEOUT):
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1 FROM users LIMIT 1"))
    except Exception as e:  # noqa: BLE001 - any DB problem must not break the ping
        log.warning("ping: bazaga ulanib bo'lmadi: %r", e)
        return web.Response(text="ok, db error")
    return web.Response(text="ok")


def create_web_app(bot: Bot, dp: Dispatcher, webhook_secret: str,
                   engine: AsyncEngine | None = None) -> web.Application:
    app = web.Application()
    if engine is not None:
        app[ENGINE_KEY] = engine
    app.router.add_get("/health", health)
    app.router.add_get("/ping", ping)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=webhook_secret).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    return app


async def run_polling(settings: Settings, bot: Bot, dp: Dispatcher) -> None:
    await bot.delete_webhook()
    log.info("polling rejimi ishga tushdi")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


async def run_webhook(settings: Settings, bot: Bot, dp: Dispatcher,
                      engine: AsyncEngine | None = None) -> None:
    """Serve inside the caller's event loop (the DB pool is bound to it)."""
    assert settings.webhook_secret and settings.base_url
    app = create_web_app(bot, dp, settings.webhook_secret, engine)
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
            await run_webhook(settings, bot, dp, engine)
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
