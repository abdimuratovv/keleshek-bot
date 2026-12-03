import pytest

from bot.config import ConfigError, load_settings, normalize_db_url


def test_minimal_env_defaults():
    s = load_settings({"BOT_TOKEN": "123:abc", "ADMIN_IDS": "1, 22 ,333"})
    assert s.admin_ids == frozenset({1, 22, 333})
    assert s.bot_mode == "polling"
    assert s.database_url == "sqlite+aiosqlite:///data/bot.db"
    assert s.port == 8080 and s.webhook_secret is None


def test_missing_token_raises():
    with pytest.raises(ConfigError, match="BOT_TOKEN"):
        load_settings({})


def test_bad_admin_ids_raises():
    with pytest.raises(ConfigError, match="ADMIN_IDS"):
        load_settings({"BOT_TOKEN": "1:a", "ADMIN_IDS": "12,abc"})


def test_empty_admin_ids_allowed():
    assert load_settings({"BOT_TOKEN": "1:a"}).admin_ids == frozenset()


def test_bad_bot_mode_raises():
    with pytest.raises(ConfigError, match="BOT_MODE"):
        load_settings({"BOT_TOKEN": "1:a", "BOT_MODE": "carrier-pigeon"})


def test_bad_port_raises():
    with pytest.raises(ConfigError, match="PORT"):
        load_settings({"BOT_TOKEN": "1:a", "PORT": "abc"})


def test_webhook_requires_secret_and_url():
    with pytest.raises(ConfigError, match="WEBHOOK_SECRET"):
        load_settings({"BOT_TOKEN": "1:a", "BOT_MODE": "webhook", "BASE_URL": "https://x.onrender.com"})
    with pytest.raises(ConfigError, match="BASE_URL"):
        load_settings({"BOT_TOKEN": "1:a", "BOT_MODE": "webhook", "WEBHOOK_SECRET": "s3cret_A-1"})


def test_render_external_url_fallback():
    s = load_settings({"BOT_TOKEN": "1:a", "BOT_MODE": "webhook", "WEBHOOK_SECRET": "abc",
                       "RENDER_EXTERNAL_URL": "https://k.onrender.com/"})
    assert s.base_url == "https://k.onrender.com"   # oxiridagi "/" olib tashlanadi


def test_webhook_secret_charset():
    with pytest.raises(ConfigError, match="WEBHOOK_SECRET"):
        load_settings({"BOT_TOKEN": "1:a", "BOT_MODE": "webhook", "WEBHOOK_SECRET": "bad secret!",
                       "BASE_URL": "https://x"})


@pytest.mark.parametrize("raw,expected", [
    ("postgresql://u:p@h:5432/db", "postgresql+asyncpg://u:p@h:5432/db"),
    ("postgres://u:p@h:5432/db", "postgresql+asyncpg://u:p@h:5432/db"),
    ("postgresql+asyncpg://u:p@h/db", "postgresql+asyncpg://u:p@h/db"),
    ("sqlite+aiosqlite:///data/bot.db", "sqlite+aiosqlite:///data/bot.db"),
])
def test_normalize_db_url(raw, expected):
    assert normalize_db_url(raw) == expected
