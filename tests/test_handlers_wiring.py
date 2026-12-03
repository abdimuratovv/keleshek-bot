from types import SimpleNamespace

from bot.config import Settings
from bot.handlers import build_router
from bot.handlers.common import IsAdmin, IsRegistered
from bot.handlers.modules import answer_verdict, option_count
from bot.keyboards import AnswerCB
from bot.session import apply_answer, new_run


def _all_handlers(router):
    for obs in (router.message, router.callback_query):
        yield from obs.handlers
    for sub in router.sub_routers:
        yield from _all_handlers(sub)


def test_router_builds_and_registers_all():
    r = build_router()
    names = {h.callback.__name__ for h in _all_handlers(r)}
    for expected in ["cmd_start", "got_first_name", "got_last_name", "cmd_menu", "on_menu",
                     "on_answer", "on_next", "text_during_run", "cmd_results", "fallback_message",
                     "fallback_callback"]:
        assert expected in names


def test_router_order_and_fallback_last():
    r = build_router()
    assert [s.name for s in r.sub_routers] == ["registration", "admin", "modules", "menu"]
    menu = r.sub_routers[-1]
    assert menu.message.handlers[-1].callback.__name__ == "fallback_message"
    assert menu.callback_query.handlers[-1].callback.__name__ == "fallback_callback"


def test_build_router_can_be_called_twice():
    # sub-routers are created per call; reusing one would raise "already attached"
    first, second = build_router(), build_router()
    expected = ["registration", "admin", "modules", "menu"]
    assert [s.name for s in first.sub_routers] == expected
    assert [s.name for s in second.sub_routers] == expected
    assert first.sub_routers[0] is not second.sub_routers[0]


def test_option_count_matches_content(real_content):
    c = real_content
    assert option_count(c, "career", 0) == 4
    assert option_count(c, "quiz", 9) == 4
    assert option_count(c, "story", 5) == 3
    assert option_count(c, "confidence", 3) == len(c.confidence.scale) == 4


def _cb(run, q=0, opt=0, module=None):
    return AnswerCB(module=module or run.module, run=run.run_id, q=q, opt=opt)


def test_answer_verdict_ok(real_content):
    run = new_run("story")
    assert answer_verdict(real_content, run, _cb(run, opt=2)) == "ok"


def test_answer_verdict_out_of_range_opt_is_duplicate(real_content):
    run = new_run("story")
    assert answer_verdict(real_content, run, _cb(run, opt=3)) == "duplicate"
    assert answer_verdict(real_content, run, _cb(run, opt=-1)) == "duplicate"


def test_answer_verdict_passes_through_stale_and_duplicate(real_content):
    run = new_run("quiz")
    assert answer_verdict(real_content, None, _cb(run)) == "stale"
    assert answer_verdict(real_content, run, _cb(run, module="career")) == "stale"
    waiting = apply_answer(run, 1)  # quiz now waits for "next"
    assert answer_verdict(real_content, waiting, _cb(run, opt=1)) == "duplicate"


def test_answer_verdict_finished_run_is_duplicate(real_content):
    run = new_run("career")
    run.index = 12  # finished run kept in FSM data; a forged q=12 must not IndexError
    assert answer_verdict(real_content, run, _cb(run, q=12)) == "duplicate"
    assert answer_verdict(real_content, run, _cb(run, q=11)) == "duplicate"


class _FakeRepo:
    def __init__(self, users):
        self.users = users

    async def get_user(self, tg_id):
        return self.users.get(tg_id)


def _event(user_id):
    return SimpleNamespace(from_user=SimpleNamespace(id=user_id))


async def test_is_registered_returns_user_or_false():
    user = SimpleNamespace(tg_id=5, first_name="Aysulu")
    repo = _FakeRepo({5: user})
    assert await IsRegistered()(_event(5), repo=repo) == {"user": user}
    assert await IsRegistered()(_event(6), repo=repo) is False


async def test_is_registered_without_sender_is_false():
    repo = _FakeRepo({})
    assert await IsRegistered()(SimpleNamespace(from_user=None), repo=repo) is False


def _settings(admins):
    return Settings(bot_token="t", admin_ids=frozenset(admins), database_url="sqlite://",
                    bot_mode="polling", webhook_secret=None, base_url=None, port=8080)


async def test_is_admin():
    settings = _settings({7})
    assert await IsAdmin()(_event(7), settings=settings) is True
    assert await IsAdmin()(_event(8), settings=settings) is False
    assert await IsAdmin()(SimpleNamespace(from_user=None), settings=settings) is False
