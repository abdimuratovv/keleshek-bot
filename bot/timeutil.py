"""Time helpers: DB stores UTC, users see Asia/Tashkent (pure)."""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

TASHKENT = ZoneInfo("Asia/Tashkent")


def as_utc(dt: datetime) -> datetime:
    """Naive datetimes are assumed to be UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_local(dt: datetime) -> datetime:
    return as_utc(dt).astimezone(TASHKENT)


def fmt_local(dt: datetime) -> str:
    return to_local(dt).strftime("%d.%m.%Y %H:%M")


def local_date(dt: datetime) -> date:
    return to_local(dt).date()
