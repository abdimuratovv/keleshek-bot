from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from bot.db import Base, Repo, init_db, make_engine, rls_statements

BIG_ID = 7_000_000_001
T0 = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self):
        self.t = T0

    def __call__(self):
        self.t += timedelta(minutes=1)
        return self.t


@pytest.fixture
async def repo(tmp_path):
    engine = make_engine(f"sqlite+aiosqlite:///{tmp_path}/t.db")
    await init_db(engine)
    yield Repo(async_sessionmaker(engine, expire_on_commit=False), now=Clock())
    await engine.dispose()


async def test_create_and_get_user_bigint(repo):
    await repo.create_user(BIG_ID, "Aysulu", "Bekmuratova", None)
    u = await repo.get_user(BIG_ID)
    assert u.first_name == "Aysulu" and u.created_at.tzinfo is not None
    assert u.tg_id == BIG_ID and u.username is None


async def test_get_user_missing(repo):
    assert await repo.get_user(1) is None


async def test_create_user_twice_updates(repo):
    first = await repo.create_user(BIG_ID, "Aysulu", "Bekmuratova", None)
    second = await repo.create_user(BIG_ID, "Gulnara", "Esemuratova", "gul")
    assert second.first_name == "Gulnara"
    assert second.last_name == "Esemuratova"
    assert second.username == "gul"
    users = await repo.all_users()
    assert len(users) == 1
    assert users[0].first_name == "Gulnara"
    assert users[0].created_at == first.created_at


async def test_latest_attempts_returns_newest(repo):
    await repo.create_user(BIG_ID, "A", "B", None)
    await repo.save_attempt(BIG_ID, "career", "ai", 5, {"scores": {"ai": 5}})
    second = await repo.save_attempt(BIG_ID, "career", "business", 6, {"scores": {"business": 6}})
    latest = await repo.latest_attempts(BIG_ID)
    assert set(latest) == {"career"}
    assert latest["career"].id == second.id
    assert latest["career"].result_key == "business"
    assert latest["career"].finished_at.tzinfo is not None


async def test_latest_attempts_multiple_modules_and_users(repo):
    await repo.create_user(BIG_ID, "A", "B", None)
    await repo.create_user(2, "C", "D", None)
    await repo.save_attempt(BIG_ID, "career", "ai", 5, {})
    await repo.save_attempt(BIG_ID, "quiz", "quiz_high", 9, {})
    await repo.save_attempt(2, "story", "leader", None, {})
    latest = await repo.latest_attempts(BIG_ID)
    assert set(latest) == {"career", "quiz"}
    assert await repo.latest_attempts(999) == {}


async def test_latest_attempts_tie_breaks_by_id(tmp_path):
    engine = make_engine(f"sqlite+aiosqlite:///{tmp_path}/t.db")
    await init_db(engine)
    repo = Repo(async_sessionmaker(engine, expire_on_commit=False), now=lambda: T0)
    await repo.create_user(BIG_ID, "A", "B", None)
    await repo.save_attempt(BIG_ID, "quiz", "quiz_low", 1, {})
    b = await repo.save_attempt(BIG_ID, "quiz", "quiz_high", 9, {})
    assert (await repo.latest_attempts(BIG_ID))["quiz"].id == b.id
    await engine.dispose()


async def test_all_attempts_sorted(repo):
    await repo.create_user(BIG_ID, "A", "B", None)
    await repo.create_user(2, "C", "D", None)
    a = await repo.save_attempt(BIG_ID, "career", "ai", 5, {})
    b = await repo.save_attempt(2, "quiz", "quiz_high", 9, {})
    c = await repo.save_attempt(BIG_ID, "story", "leader", None, {})
    got = await repo.all_attempts()
    assert [x.id for x in got] == [a.id, b.id, c.id]
    assert all(x.finished_at.tzinfo is not None for x in got)
    assert got[0].finished_at < got[1].finished_at < got[2].finished_at
    assert got[2].score is None


async def test_all_users_sorted_by_created_at(repo):
    await repo.create_user(30, "C", "C", None)
    await repo.create_user(10, "A", "A", None)
    assert [u.tg_id for u in await repo.all_users()] == [30, 10]


async def test_details_roundtrip(repo):
    await repo.create_user(BIG_ID, "A", "B", None)
    details = {"scores": {"ai": 5}, "answers": ["ai"]}
    await repo.save_attempt(BIG_ID, "career", "ai", 5, details)
    latest = await repo.latest_attempts(BIG_ID)
    assert latest["career"].details == details
    assert (await repo.all_attempts())[0].details == details


async def test_make_engine_creates_sqlite_parent_dir(tmp_path):
    engine = make_engine(f"sqlite+aiosqlite:///{tmp_path}/sub/dir/t.db")
    await init_db(engine)
    assert (tmp_path / "sub" / "dir" / "t.db").exists()
    await engine.dispose()


def test_rls_enabled_for_every_table_on_postgres():
    # Supabase exposes `public` tables to the anon role via its Data API unless RLS is on
    assert rls_statements("postgresql") == [
        "ALTER TABLE users ENABLE ROW LEVEL SECURITY",
        "ALTER TABLE attempts ENABLE ROW LEVEL SECURITY",
    ]
    assert {t.name for t in Base.metadata.sorted_tables} == {"users", "attempts"}


def test_no_rls_statements_for_sqlite():
    assert rls_statements("sqlite") == []


async def test_postgres_engine_dialect_name_matches_rls_check():
    engine = make_engine("postgresql+asyncpg://u:p@localhost:5432/db")  # no connection made
    try:
        assert rls_statements(engine.dialect.name)
    finally:
        await engine.dispose()
