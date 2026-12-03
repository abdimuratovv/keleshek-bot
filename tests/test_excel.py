from datetime import datetime, timezone
from io import BytesIO

from openpyxl import load_workbook

from bot.db import Attempt, User
from bot.excel import build_results_workbook, results_filename

UTC = timezone.utc


def _user(tg_id=1, first="Aysulıw", last="Qalmuratova", username="aysulyw"):
    return User(tg_id=tg_id, first_name=first, last_name=last, username=username,
                created_at=datetime(2026, 12, 3, 20, 30, tzinfo=UTC))


def _attempt(tg_id, module, result_key, finished, score=None, scores=None):
    details = {"scores": scores} if scores is not None else {}
    return Attempt(tg_id=tg_id, module=module, result_key=result_key, score=score,
                   details=details, finished_at=finished)


def _wb(content, users, attempts):
    return load_workbook(BytesIO(build_results_workbook(content, users, attempts)))


def test_sheet_names(real_content):
    wb = _wb(real_content, [], [])
    assert wb.sheetnames == ["Paydalanıwshılar", "Jónelis testi", "Ózińe isenim",
                             "Viktorina", "Keleshektegi bir kún"]


def test_excel_lists_all_attempts_sorted(real_content):
    late = datetime(2026, 12, 5, 10, 0, tzinfo=UTC)
    early = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)
    attempts = [_attempt(1, "career", "ai", late), _attempt(1, "career", "business", early)]
    ws = _wb(real_content, [_user()], attempts)["Jónelis testi"]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 2
    assert rows[0][2] == "03.12.2026 15:00" and rows[1][2] == "05.12.2026 15:00"
    assert rows[0][3] == real_content.career.directions["business"].name
    assert rows[0][0] == "Aysulıw" and rows[0][1] == "Qalmuratova"


def test_excel_uses_tashkent_time(real_content):
    finished = datetime(2026, 12, 3, 20, 30, tzinfo=UTC)
    wb = _wb(real_content, [_user()], [_attempt(1, "quiz", "quiz_high", finished, score=9)])
    ws = wb["Viktorina"]
    assert ws["C2"].value == "04.12.2026 01:30"
    assert ws["E2"].value == 9
    assert wb["Paydalanıwshılar"]["D2"].value == "04.12.2026 01:30"


def test_career_score_columns(real_content):
    scores = {"languages": 3, "mobilography": 1, "ai": 5}
    att = _attempt(1, "career", "ai", datetime(2026, 12, 3, 10, 0, tzinfo=UTC), scores=scores)
    ws = _wb(real_content, [_user()], [att])["Jónelis testi"]
    header = [c.value for c in ws[1]]
    names = [real_content.career.directions[k].name for k in real_content.career.direction_order]
    assert header[5:] == names and len(names) == 6
    assert [c.value for c in ws[2]][5:] == [3, 1, 0, 0, 5, 0]


def test_story_trait_columns(real_content):
    scores = {"leader": 2, "helper": 4}
    att = _attempt(1, "story", "helper", datetime(2026, 12, 3, 10, 0, tzinfo=UTC), scores=scores)
    ws = _wb(real_content, [_user()], [att])["Keleshektegi bir kún"]
    names = [real_content.story.traits[k].name for k in real_content.story.trait_order]
    assert [c.value for c in ws[1]][5:] == names
    assert [c.value for c in ws[2]][5:] == [2, 0, 0, 4]


def test_empty_module_sheet_has_header_only(real_content):
    ws = _wb(real_content, [_user()], [])["Ózińe isenim"]
    assert ws.max_row == 1
    assert [c.value for c in ws[1]] == ["Atı", "Familiyası", "Sána-waqıt", "Nátiyje", "Ball"]
    assert ws.freeze_panes == "A2"
    assert all(c.font.bold for c in ws[1])


def test_username_blank_when_missing(real_content):
    users = [_user(1, username=None), _user(2, first="B", username="bb")]
    attempts = [_attempt(1, "quiz", "quiz_low", datetime(2026, 12, 3, 10, 0, tzinfo=UTC), score=1),
                _attempt(2, "quiz", "quiz_low", datetime(2026, 12, 3, 11, 0, tzinfo=UTC), score=2),
                _attempt(2, "career", "ai", datetime(2026, 12, 3, 11, 0, tzinfo=UTC)),
                _attempt(2, "career", "ai", datetime(2026, 12, 3, 12, 0, tzinfo=UTC))]
    ws = _wb(real_content, users, attempts)["Paydalanıwshılar"]
    assert [c.value for c in ws[1]] == ["Atı", "Familiyası", "Telegram username",
                                         "Dizimnen ótken sána", "Tapsırılǵan modullar"]
    assert ws["C2"].value is None and ws["E2"].value == 1
    assert ws["C3"].value == "@bb" and ws["E3"].value == 2  # distinct modules


def test_missing_user_leaves_name_blank(real_content):
    att = _attempt(99, "quiz", "quiz_low", datetime(2026, 12, 3, 10, 0, tzinfo=UTC), score=1)
    ws = _wb(real_content, [], [att])["Viktorina"]
    assert ws["A2"].value is None and ws["B2"].value is None and ws["E2"].value == 1


def test_results_filename():
    assert results_filename(datetime(2026, 12, 3, 20, 30, tzinfo=UTC)) == "natijalar_2026-12-04.xlsx"
