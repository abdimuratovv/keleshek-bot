from datetime import date, datetime, timezone

from bot.timeutil import as_utc, fmt_local, local_date, to_local


def test_fmt_local_crosses_midnight():
    dt = datetime(2026, 12, 3, 20, 30, tzinfo=timezone.utc)
    assert fmt_local(dt) == "04.12.2026 01:30"
    assert local_date(dt) == date(2026, 12, 4)


def test_as_utc_naive():
    assert as_utc(datetime(2026, 1, 1, 5)).tzinfo == timezone.utc


def test_as_utc_aware_converted():
    dt = to_local(datetime(2026, 1, 1, 5, tzinfo=timezone.utc))
    assert as_utc(dt) == datetime(2026, 1, 1, 5, tzinfo=timezone.utc)
    assert as_utc(dt).utcoffset().total_seconds() == 0
