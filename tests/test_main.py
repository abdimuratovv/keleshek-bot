from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from sqlalchemy.ext.asyncio import async_sessionmaker

from bot.config import Settings
from bot.content import load_content
from bot.db import Repo, init_db, make_engine
from bot.main import build_dispatcher, create_web_app
from tests.conftest import ROOT


async def test_health(aiohttp_client):
    bot = Bot("123456:TEST")
    try:
        client = await aiohttp_client(create_web_app(bot, Dispatcher(), "sekret"))
        r = await client.get("/health")
        assert r.status == 200 and await r.text() == "OK"
    finally:
        await bot.session.close()


async def test_ping_without_engine(aiohttp_client):
    bot = Bot("123456:TEST")
    try:
        client = await aiohttp_client(create_web_app(bot, Dispatcher(), "sekret"))
        r = await client.get("/ping")
        assert r.status == 200 and await r.text() == "ok"
        r = await client.head("/ping")
        assert r.status == 200
    finally:
        await bot.session.close()


async def test_ping_queries_db(aiohttp_client, tmp_path):
    bot = Bot("123456:TEST")
    engine = make_engine(f"sqlite+aiosqlite:///{(tmp_path / 'p.db').as_posix()}")
    try:
        await init_db(engine)
        client = await aiohttp_client(create_web_app(bot, Dispatcher(), "sekret", engine))
        r = await client.get("/ping")
        body = await r.text()
        assert r.status == 200 and body == "ok" and len(body) < 100
    finally:
        await bot.session.close()
        await engine.dispose()


async def test_ping_survives_db_error(aiohttp_client, tmp_path):
    bot = Bot("123456:TEST")
    engine = make_engine(f"sqlite+aiosqlite:///{(tmp_path / 'empty.db').as_posix()}")
    try:  # no init_db: table "users" is missing, so the query fails
        client = await aiohttp_client(create_web_app(bot, Dispatcher(), "sekret", engine))
        r = await client.get("/ping")
        assert r.status == 200 and await r.text() == "ok, db error"
    finally:
        await bot.session.close()
        await engine.dispose()


async def test_webhook_rejects_wrong_secret(aiohttp_client):
    bot = Bot("123456:TEST")
    try:
        client = await aiohttp_client(create_web_app(bot, Dispatcher(), "sekret"))
        r = await client.post("/webhook", json={"update_id": 1},
                              headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"})
        assert r.status == 401
    finally:
        await bot.session.close()


async def test_build_dispatcher_has_data(tmp_path):
    engine = make_engine(f"sqlite+aiosqlite:///{(tmp_path / 'b.db').as_posix()}")
    try:
        await init_db(engine)
        repo = Repo(async_sessionmaker(engine, expire_on_commit=False))
        content = load_content(ROOT / "content")
        settings = Settings(bot_token="123:abc", admin_ids=frozenset({1}), database_url="",
                            bot_mode="polling", webhook_secret=None, base_url=None, port=8080)
        dp = build_dispatcher(settings, repo, content)
        assert dp["repo"] is repo and dp["content"] is content and dp["settings"] is settings
        assert isinstance(dp.fsm.storage, MemoryStorage)
    finally:
        await engine.dispose()
