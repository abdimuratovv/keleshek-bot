import pytest

from bot.names import normalize_name


@pytest.mark.parametrize("raw,expected", [
    ("  aysulu  ", "Aysulu"), ("AYSULU", "Aysulu"), ("ali-bek", "Ali-Bek"),
    ("Gulnoʻza", "Gulno'za"), ("Gulno’za", "Gulno'za"), ("Аружан", "Аружан"),
    ("ǵulayım", "Ǵulayım"), ("Ayşa   Nur", "Ayşa Nur"),
    ("g\u0301ulayım", "Ǵulayım"),  # decomposed g + combining acute (R3)
])
def test_normalize_name_valid(raw, expected):
    assert normalize_name(raw) == expected


@pytest.mark.parametrize("raw", ["", "A", "123", "Ays4lu", "😀😀", "-Aysulu", "Aysulu'", "a" * 41, "!!"])
def test_normalize_name_invalid(raw):
    assert normalize_name(raw) is None
