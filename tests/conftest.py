from pathlib import Path

import pytest

from bot.content import load_content

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def real_content():
    return load_content(ROOT / "content")
