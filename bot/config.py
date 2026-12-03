"""Muhit o'zgaruvchilaridan sozlamalarni yuklash."""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///data/bot.db"
_SECRET_RE = re.compile(r"^[A-Za-z0-9_-]{1,256}$")


class ConfigError(Exception):
    """Sozlamalar noto'g'ri yoki yetishmaydi."""


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_ids: frozenset[int]
    database_url: str
    bot_mode: Literal["polling", "webhook"]
    webhook_secret: str | None
    base_url: str | None
    port: int


def normalize_db_url(url: str) -> str:
    """Postgres URL'ni SQLAlchemy asyncpg drayveriga moslaydi."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix):]
    return url


def _get(env: Mapping[str, str], key: str) -> str | None:
    value = env.get(key)
    if value is None:
        return None
    value = value.strip()
    return value or None


def _parse_admin_ids(raw: str | None) -> frozenset[int]:
    if not raw:
        return frozenset()
    ids: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            ids.add(int(part))
        except ValueError:
            raise ConfigError(f"ADMIN_IDS: noto'g'ri qiymat {part!r}") from None
    return frozenset(ids)


def load_settings(env: Mapping[str, str]) -> Settings:
    token = _get(env, "BOT_TOKEN")
    if not token:
        raise ConfigError("BOT_TOKEN majburiy")

    admin_ids = _parse_admin_ids(env.get("ADMIN_IDS"))

    mode = _get(env, "BOT_MODE") or "polling"
    if mode not in ("polling", "webhook"):
        raise ConfigError(f"BOT_MODE 'polling' yoki 'webhook' bo'lishi kerak, berilgan: {mode!r}")

    port_raw = _get(env, "PORT") or "8080"
    try:
        port = int(port_raw)
    except ValueError:
        raise ConfigError(f"PORT butun son bo'lishi kerak, berilgan: {port_raw!r}") from None

    base_url = _get(env, "BASE_URL") or _get(env, "RENDER_EXTERNAL_URL")
    if base_url:
        base_url = base_url.rstrip("/")

    secret = _get(env, "WEBHOOK_SECRET")
    if mode == "webhook":
        if not secret:
            raise ConfigError("WEBHOOK_SECRET webhook rejimida majburiy")
        if not _SECRET_RE.match(secret):
            raise ConfigError("WEBHOOK_SECRET faqat A-Z, a-z, 0-9, _ va - belgilaridan iborat (1..256) bo'lishi kerak")
        if not base_url:
            raise ConfigError("BASE_URL (yoki RENDER_EXTERNAL_URL) webhook rejimida majburiy")

    database_url = normalize_db_url(_get(env, "DATABASE_URL") or DEFAULT_DATABASE_URL)

    return Settings(
        bot_token=token,
        admin_ids=admin_ids,
        database_url=database_url,
        bot_mode=mode,  # type: ignore[arg-type]
        webhook_secret=secret,
        base_url=base_url,
        port=port,
    )
