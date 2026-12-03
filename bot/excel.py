"""Admin Excel export, built entirely in memory (no disk writes)."""
from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from .content import MODULE_IDS, Content
from .db import Attempt, User
from .render import result_title
from .timeutil import fmt_local, local_date

MAX_COL_WIDTH = 50


def results_filename(now: datetime) -> str:
    return f"natijalar_{local_date(now).isoformat()}.xlsx"


def _extra_columns(content: Content, module: str) -> list[tuple[str, str]]:
    """(score key, header) pairs for per-direction / per-trait columns."""
    if module == "career":
        return [(k, content.career.directions[k].name) for k in content.career.direction_order]
    if module == "story":
        return [(k, content.story.traits[k].name) for k in content.story.trait_order]
    return []


def _fill_sheet(ws, header: list[str], rows: list[list]) -> None:
    ws.append(header)
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "A2"
    for idx, column in enumerate(ws.columns, start=1):
        longest = max((len(str(c.value)) for c in column if c.value is not None), default=0)
        ws.column_dimensions[get_column_letter(idx)].width = min(longest + 2, MAX_COL_WIDTH)


def build_results_workbook(content: Content, users: list[User], attempts: list[Attempt]) -> bytes:
    t = content.texts
    by_id = {u.tg_id: u for u in users}
    wb = Workbook()

    users_ws = wb.active
    users_ws.title = t["xlsx_sheet_users"]
    modules_done: dict[int, set[str]] = {}
    for a in attempts:
        modules_done.setdefault(a.tg_id, set()).add(a.module)
    _fill_sheet(
        users_ws,
        [t["xlsx_col_first_name"], t["xlsx_col_last_name"], t["xlsx_col_username"],
         t["xlsx_col_registered"], t["xlsx_col_modules"]],
        [[u.first_name, u.last_name, f"@{u.username}" if u.username else None,
          fmt_local(u.created_at), len(modules_done.get(u.tg_id, ()))] for u in users],
    )

    for module in MODULE_IDS:
        extra = _extra_columns(content, module)
        header = [t["xlsx_col_first_name"], t["xlsx_col_last_name"], t["xlsx_col_datetime"],
                  t["xlsx_col_result"], t["xlsx_col_score"], *[name for _, name in extra]]
        rows = []
        for a in sorted((x for x in attempts if x.module == module), key=lambda x: x.finished_at):
            u = by_id.get(a.tg_id)
            scores = (a.details or {}).get("scores", {})
            rows.append([
                u.first_name if u else None, u.last_name if u else None,
                fmt_local(a.finished_at), result_title(content, module, a.result_key), a.score,
                *[scores.get(key, 0) for key, _ in extra],
            ])
        _fill_sheet(wb.create_sheet(t[f"xlsx_sheet_{module}"]), header, rows)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
