"""Database layer: SQLAlchemy 2.0 async models, engine factory and repository."""
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (JSON, BigInteger, DateTime, ForeignKey, Integer, String, select,
                        text)
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from bot.timeutil import as_utc


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    tg_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    first_name: Mapped[str] = mapped_column(String, nullable=False)
    last_name: Mapped[str] = mapped_column(String, nullable=False)
    username: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    tg_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.tg_id"), nullable=False)
    module: Mapped[str] = mapped_column(String(20), nullable=False)
    result_key: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False)
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


def make_engine(url: str) -> AsyncEngine:
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite":
        if parsed.database and parsed.database != ":memory:":
            Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)
        return create_async_engine(url)
    return create_async_engine(url, pool_size=5, max_overflow=0, pool_pre_ping=True)


def rls_statements(dialect: str) -> list[str]:
    """Postgres only: enable row level security on every table (idempotent).

    Supabase serves tables in `public` to the anon/authenticated roles through its Data
    API; with RLS on and no policies they see nothing. The bot connects as the table
    owner, which bypasses RLS, so it keeps full access.
    """
    if dialect != "postgresql":
        return []
    return [f"ALTER TABLE {t.name} ENABLE ROW LEVEL SECURITY" for t in Base.metadata.sorted_tables]


async def init_db(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        for statement in rls_statements(conn.dialect.name):
            await conn.execute(text(statement))


def _utc_user(user: User) -> User:
    user.created_at = as_utc(user.created_at)
    return user


def _utc_attempt(attempt: Attempt) -> Attempt:
    attempt.finished_at = as_utc(attempt.finished_at)
    return attempt


class Repo:
    def __init__(
        self,
        sessionmaker: async_sessionmaker,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self._sm = sessionmaker
        self._now = now

    async def get_user(self, tg_id: int) -> User | None:
        async with self._sm() as session:
            user = await session.get(User, tg_id)
            return _utc_user(user) if user else None

    async def create_user(
        self, tg_id: int, first_name: str, last_name: str, username: str | None
    ) -> User:
        async with self._sm() as session:
            user = await session.get(User, tg_id)
            if user is None:
                user = User(
                    tg_id=tg_id,
                    first_name=first_name,
                    last_name=last_name,
                    username=username,
                    created_at=as_utc(self._now()),
                )
                session.add(user)
            else:
                user.first_name = first_name
                user.last_name = last_name
                user.username = username
            await session.commit()
            await session.refresh(user)
            return _utc_user(user)

    async def save_attempt(
        self, tg_id: int, module: str, result_key: str, score: int | None, details: dict
    ) -> Attempt:
        async with self._sm() as session:
            attempt = Attempt(
                tg_id=tg_id,
                module=module,
                result_key=result_key,
                score=score,
                details=details,
                finished_at=as_utc(self._now()),
            )
            session.add(attempt)
            await session.commit()
            await session.refresh(attempt)
            return _utc_attempt(attempt)

    async def latest_attempts(self, tg_id: int) -> dict[str, Attempt]:
        async with self._sm() as session:
            rows = await session.scalars(
                select(Attempt)
                .where(Attempt.tg_id == tg_id)
                .order_by(Attempt.finished_at, Attempt.id)
            )
            # ascending order: later rows overwrite earlier ones -> newest wins
            return {a.module: _utc_attempt(a) for a in rows}

    async def all_users(self) -> list[User]:
        async with self._sm() as session:
            rows = await session.scalars(select(User).order_by(User.created_at, User.tg_id))
            return [_utc_user(u) for u in rows]

    async def all_attempts(self) -> list[Attempt]:
        async with self._sm() as session:
            rows = await session.scalars(select(Attempt).order_by(Attempt.finished_at, Attempt.id))
            return [_utc_attempt(a) for a in rows]
