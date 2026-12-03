"""End-to-end handler flows through a real Dispatcher with a fake Telegram session."""
from datetime import datetime, timezone

import pytest
from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendDocument, SendMessage
from aiogram.types import CallbackQuery, Chat, Message, Update
from aiogram.types import User as TgUser
from sqlalchemy.ext.asyncio import async_sessionmaker

from bot.config import Settings
from bot.db import Repo, init_db, make_engine
from bot.handlers import build_router
from bot.handlers.common import ModuleRun, Registration
from bot.keyboards import AnswerCB, MenuCB, NextCB, result_kb
from bot.render import render_result

USER_ID = 42
ADMIN_ID = 42
CHAT = Chat(id=USER_ID, type="private")
SENDER = TgUser(id=USER_ID, is_bot=False, first_name="x", username="aysulu")


def _now():
    return datetime.now(timezone.utc)


class FakeSession(BaseSession):
    """Records every Bot API call and returns a plausible result."""

    def __init__(self):
        super().__init__()
        self.calls = []
        self.expired_queries = False  # simulate answers after a cold start

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if isinstance(method, AnswerCallbackQuery):
            if self.expired_queries:
                raise TelegramBadRequest(method, "Bad Request: query is too old and response "
                                                 "timeout expired or query ID is invalid")
            return True
        return Message(message_id=len(self.calls), date=_now(), chat=CHAT,
                       text=getattr(method, "text", None) or "")

    async def close(self):
        pass

    async def stream_content(self, *args, **kwargs):  # pragma: no cover - unused
        yield b""


class Harness:
    def __init__(self, repo, content, admin_ids):
        self.repo, self.content = repo, content
        self.session = FakeSession()
        self.bot = Bot("123:abc", session=self.session)
        self._update_id = 0
        self.restart(admin_ids)

    def restart(self, admin_ids=frozenset({ADMIN_ID})):
        """A fresh Dispatcher + MemoryStorage, like a Render redeploy (DB survives)."""
        self.dp = Dispatcher(storage=MemoryStorage())
        self.dp["repo"], self.dp["content"] = self.repo, self.content
        self.dp["settings"] = Settings(bot_token="123:abc", admin_ids=frozenset(admin_ids),
                                       database_url="", bot_mode="polling",
                                       webhook_secret=None, base_url=None, port=8080)
        self.dp.include_router(build_router())
        self.fsm = self.dp.fsm.resolve_context(self.bot, USER_ID, USER_ID)

    def _next_id(self):
        self._update_id += 1
        return self._update_id

    async def text(self, text):
        uid = self._next_id()
        await self.dp.feed_update(self.bot, Update(update_id=uid, message=Message(
            message_id=uid, date=_now(), chat=CHAT, from_user=SENDER, text=text)))

    async def press(self, data, with_message=True):
        uid = self._next_id()
        message = Message(message_id=1, date=_now(), chat=CHAT, text="q") if with_message else None
        await self.dp.feed_update(self.bot, Update(update_id=uid, callback_query=CallbackQuery(
            id=str(uid), from_user=SENDER, chat_instance="c", data=data.pack(), message=message)))

    def calls(self, kind, since=0):
        return [c for c in self.session.calls[since:] if isinstance(c, kind)]

    def last(self, kind):
        return self.calls(kind)[-1]

    def mark(self):
        return len(self.session.calls)

    async def register(self):
        await self.text("/start")
        await self.text("aysulu")
        await self.text("bekmuratova")

    async def run_id(self):
        return (await self.fsm.get_data())["run"]["run_id"]


@pytest.fixture
async def repo():
    engine = make_engine("sqlite+aiosqlite:///:memory:")
    await init_db(engine)
    yield Repo(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()


@pytest.fixture
def harness(repo, real_content):
    return Harness(repo, real_content, {ADMIN_ID})


def _alerts(h, since=0):
    return [c for c in h.calls(AnswerCallbackQuery, since) if c.show_alert]


async def test_registration_flow(harness):
    h = harness
    await h.text("/start")
    assert await h.fsm.get_state() == Registration.first_name
    await h.text("12345")  # rejected, state unchanged
    assert h.last(SendMessage).text == h.content.texts["invalid_name"]
    assert await h.fsm.get_state() == Registration.first_name
    await h.text("  aysulu ")
    assert await h.fsm.get_state() == Registration.last_name
    await h.text("bekmuratova")
    user = await h.repo.get_user(USER_ID)
    assert (user.first_name, user.last_name, user.username) == ("Aysulu", "Bekmuratova", "aysulu")
    assert await h.fsm.get_state() is None
    sent = h.calls(SendMessage)
    assert sent[-2].text.startswith("Raxmet, Aysulu!")
    assert sent[-1].reply_markup is not None  # main menu


async def test_unregistered_button_press_starts_registration(harness):
    h = harness
    await h.press(MenuCB(action="home"))
    assert await h.fsm.get_state() == Registration.first_name
    assert h.last(SendMessage).text == h.content.texts["ask_first_name"]


async def test_quiz_run_ignores_double_taps_and_forged_options(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="quiz"))
    assert await h.fsm.get_state() == ModuleRun.active
    run = await h.run_id()
    start = h.mark()
    for q in range(10):
        await h.press(AnswerCB(module="quiz", run=run, q=q, opt=0))
        await h.press(AnswerCB(module="quiz", run=run, q=q, opt=1))  # double tap
        await h.press(AnswerCB(module="quiz", run=run, q=q, opt=9))  # forged option
        await h.press(NextCB(module="quiz", run=run, q=q), with_message=(q != 3))
        await h.press(NextCB(module="quiz", run=run, q=q))  # double "next" (incl. the last)
    attempts = await h.repo.all_attempts()
    assert len(attempts) == 1
    assert attempts[0].module == "quiz"
    assert attempts[0].details["answers"] == [0] * 10
    level, correct = _expected_quiz(h.content, [0] * 10)
    assert (attempts[0].result_key, attempts[0].score) == (level, correct)
    assert attempts[0].details["correct"] == correct
    assert _alerts(h, start) == []  # no false "stale" after the final double tap
    assert await h.fsm.get_state() is None
    # every callback is answered exactly once
    assert len(h.calls(AnswerCallbackQuery, start)) == 50


async def test_double_tap_on_last_answer_is_silent(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="confidence"))
    run = await h.run_id()
    start = h.mark()
    for q in range(10):
        await h.press(AnswerCB(module="confidence", run=run, q=q, opt=0))
    late = h.mark()
    await h.press(AnswerCB(module="confidence", run=run, q=9, opt=1))  # late tap
    assert len(await h.repo.all_attempts()) == 1
    assert _alerts(h, start) == []
    assert h.calls(SendMessage, start) == []  # no extra main menu
    assert [type(c) for c in h.session.calls[late:]] == [AnswerCallbackQuery]  # answered


async def test_stale_after_restart(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="career"))
    run = await h.run_id()
    h.restart()  # FSM memory lost
    start = h.mark()
    await h.press(AnswerCB(module="career", run=run, q=0, opt=0))
    alerts = _alerts(h, start)
    assert [a.text for a in alerts] == [h.content.texts["stale"]]
    sent = h.calls(SendMessage, start)
    assert len(sent) == 1 and sent[0].reply_markup is not None  # new main-menu message
    assert await h.repo.all_attempts() == []


async def test_text_during_run_asks_for_buttons(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="story"))
    await h.text("hello")
    assert h.last(SendMessage).text == h.content.texts["use_buttons"]
    assert await h.fsm.get_state() == ModuleRun.active


async def test_admin_results(harness):
    h = harness
    await h.register()
    await h.text("/natijalar")
    assert h.last(SendMessage).text == h.content.texts["admin_no_results"]
    await h.press(MenuCB(action="confidence"))
    run = await h.run_id()
    for q in range(10):
        await h.press(AnswerCB(module="confidence", run=run, q=q, opt=0))
    await h.text("/natijalar")
    doc = h.last(SendDocument)
    assert doc.document.filename.startswith("natijalar_")
    assert doc.caption == h.content.texts["admin_file_caption"]


async def test_non_admin_results_command_shows_menu(harness):
    h = harness
    h.restart(admin_ids=frozenset())
    await h.register()
    start = h.mark()
    await h.text("/natijalar")
    sent = h.calls(SendMessage, start)
    assert [type(c) for c in h.session.calls[start:]] == [SendMessage]
    assert sent[0].text.startswith("🏠")
    assert h.calls(EditMessageText, start) == []


async def test_expired_query_on_stale_tap_still_sends_menu(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="career"))
    run = await h.run_id()
    h.restart()
    h.session.expired_queries = True
    start = h.mark()
    await h.press(AnswerCB(module="career", run=run, q=0, opt=0))
    sent = h.calls(SendMessage, start)
    assert len(sent) == 1 and sent[0].reply_markup is not None  # main menu still sent


async def test_expired_query_on_last_next_still_saves_and_shows_result(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="quiz"))
    run = await h.run_id()
    for q in range(10):
        await h.press(AnswerCB(module="quiz", run=run, q=q, opt=0))
        if q < 9:
            await h.press(NextCB(module="quiz", run=run, q=q))
    h.session.expired_queries = True
    await h.press(NextCB(module="quiz", run=run, q=9))
    attempts = await h.repo.all_attempts()
    assert len(attempts) == 1
    a = attempts[0]
    shown = h.last(EditMessageText)
    assert shown.text == render_result(h.content, "quiz", a.result_key, a.score, a.details)
    assert shown.reply_markup == result_kb(h.content.texts, "quiz")


def _expected_quiz(content, answers):
    correct = sum(1 for a, q in zip(answers, content.quiz.questions) if a == q.correct)
    level = next(lv.key for lv in content.quiz.levels if lv.min <= correct <= lv.max)
    return level, correct


async def test_career_flow_stores_direction_keys(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="career"))
    run = await h.run_id()
    picked = []
    for q, question in enumerate(h.content.career.questions):
        dirs = [o.direction for o in question.options]
        opt = dirs.index("ai") if "ai" in dirs else 0
        picked.append(dirs[opt])
        await h.press(AnswerCB(module="career", run=run, q=q, opt=opt))
    attempts = await h.repo.all_attempts()
    assert len(attempts) == 1
    a = attempts[0]
    assert (a.module, a.result_key, a.score) == ("career", "ai", 8)
    assert a.details["scores"]["ai"] == 8
    assert a.details["answers"] == picked
    assert sum(a.details["scores"].values()) == 12
    shown = h.last(EditMessageText)
    assert shown.text == render_result(h.content, "career", "ai", 8, a.details)


async def test_story_flow_stores_trait_keys(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="story"))
    run = await h.run_id()
    picked = []
    for q, scene in enumerate(h.content.story.scenes):
        traits = [o.trait for o in scene.options]
        opt = traits.index("researcher") if "researcher" in traits else 0
        picked.append(traits[opt])
        await h.press(AnswerCB(module="story", run=run, q=q, opt=opt))
        await h.press(NextCB(module="story", run=run, q=q))
    attempts = await h.repo.all_attempts()
    assert len(attempts) == 1
    a = attempts[0]
    expected = picked.count("researcher")
    assert expected >= 4
    assert (a.module, a.result_key, a.score) == ("story", "researcher", expected)
    assert a.details["scores"]["researcher"] == expected
    assert a.details["answers"] == picked
    assert sum(a.details["scores"].values()) == len(h.content.story.scenes)


async def test_confidence_flow_stores_level_and_total(harness):
    h = harness
    await h.register()
    await h.press(MenuCB(action="confidence"))
    run = await h.run_id()
    for q in range(10):
        await h.press(AnswerCB(module="confidence", run=run, q=q, opt=0))
    (a,) = await h.repo.all_attempts()
    assert (a.module, a.result_key, a.score) == ("confidence", "level_2", 28)
    assert a.details == {"answers": [0] * 10, "total": 28}


class DownRepo:
    """A repo whose database is unreachable (e.g. a paused Supabase project)."""

    def __getattr__(self, name):
        async def fail(*args, **kwargs):
            raise ConnectionRefusedError("database is down")
        return fail


async def test_db_down_still_answers_callback(real_content, caplog):
    h = Harness(DownRepo(), real_content, {ADMIN_ID})
    await h.press(MenuCB(action="career"))  # IsRegistered raises before any handler
    assert [type(c) for c in h.session.calls] == [AnswerCallbackQuery]  # no endless spinner
    assert not h.last(AnswerCallbackQuery).show_alert
    assert any(r.exc_info and isinstance(r.exc_info[1], ConnectionRefusedError)
               for r in caplog.records)


async def test_db_down_on_message_is_logged_not_raised(real_content, caplog):
    h = Harness(DownRepo(), real_content, {ADMIN_ID})
    await h.text("/menu")
    assert h.session.calls == []
    assert any(r.exc_info and isinstance(r.exc_info[1], ConnectionRefusedError)
               for r in caplog.records)
