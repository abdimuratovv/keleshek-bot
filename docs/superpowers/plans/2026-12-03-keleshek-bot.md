# "Keleshek qızları" Telegram boti — qurish rejasi (v1)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Qoraqalpoq tilidagi Telegram bot: ism-familiya bilan ro'yxatdan o'tish, 4 ta modul (yo'nalish testi, o'ziga ishonch, viktorina, hikoya-o'yin), shaxsiy natijalar va admin uchun `/natijalar` + Excel. Render (bepul) + Supabase'da ishlaydi.

**Architecture:** Telegram'dan mustaqil sof qatlam (`names`, `scoring`, `session`, `render`, `excel`, `content`) testlanadi; aiogram handlerlari yupqa bo'lib, faqat shu qatlamni chaqiradi. Barcha foydalanuvchiga ko'rinadigan matn `content/*.json` da. Baza SQLAlchemy 2.0 async orqali: lokal SQLite, production'da Supabase Postgres. Bitta jarayon: lokal `polling`, Render'da `webhook` + `/health`.

**Tech Stack:** Python 3.11+, aiogram 3.x, SQLAlchemy 2.0 async, asyncpg, aiosqlite, openpyxl, python-dotenv, tzdata; testlar: pytest, pytest-asyncio, pytest-aiohttp.

**Spec:** `docs/superpowers/specs/2026-12-03-qizlar-keleshegi-bot-design.md` — har bir implementer o'z vazifasidan oldin spec'ning tegishli bo'limini o'qiydi.

## Global Constraints

- Python **3.11+**. Bog'liqliklar `requirements.txt` da: `aiogram>=3.13,<4`, `SQLAlchemy>=2.0,<2.1`, `asyncpg>=0.29`, `aiosqlite>=0.20`, `openpyxl>=3.1`, `python-dotenv>=1.0`, `tzdata` (Windows'da `zoneinfo` uchun shart). Dev: `requirements-dev.txt` — `pytest>=8`, `pytest-asyncio>=0.23`, `pytest-aiohttp>=1.0`. `pytest.ini`: `asyncio_mode = auto`, `testpaths = tests`.
- **Foydalanuvchiga ko'rinadigan har bir matn** faqat `content/*.json` da, **qoraqalpoq tili, lotin yozuvi** (taqdimot imlosi: á, ó, ú, ı, ǵ, ń). Python kodida foydalanuvchi matni yo'q (faqat log va xato xabarlari).
- Kontent oddiy matn; `render` barcha kontent va foydalanuvchi ismlarini `html.escape` qiladi; sarlavhalar `<b>` bilan. Bot `parse_mode="HTML"` (aiogram `DefaultBotProperties`).
- Vaqt bazada **UTC** (timezone-aware) saqlanadi; foydalanuvchi va admin'ga **Asia/Tashkent** da, format `dd.mm.YYYY HH:MM`.
- `tg_id` — **BIGINT**.
- Production'da lokal faylga hech narsa yozilmaydi (Render fayl tizimi vaqtinchalik). Excel xotirada (`bytes`) yaratiladi.
- Sirlar faqat muhit o'zgaruvchilarida: `BOT_TOKEN`, `ADMIN_IDS`, `DATABASE_URL`, `BOT_MODE`, `WEBHOOK_SECRET`, `BASE_URL`, `PORT`.
- `GET /health` bazaga murojaat qilmaydi.
- Faqat **tugallangan** urinishlar bazaga yoziladi; jarayondagi holat aiogram FSM `MemoryStorage` da.
- Modul ID'lari: `career`, `confidence`, `quiz`, `story`. Yo'nalish kalitlari: `languages`, `mobilography`, `confectionery`, `advertising`, `ai`, `business`. Xislat kalitlari: `leader`, `creator`, `researcher`, `helper`.

## Review Focus

1. **Ikki marta bosish va eski tugmalar** — foydalanuvchi javob tugmasini tez ikki marta bossa yoki oldingi savol xabaridagi tugmani bossa, javob ikki marta yozilmasligi va savol o'tkazib yuborilmasligi kerak; joriy urinishga tegishli eski tugma jimgina e'tiborsiz qoldiriladi (test: Task 6, `test_duplicate_tap_is_ignored`).
2. **Restart'dan keyin tugma bosish** — Render redeploy/uxlashdan keyin FSM xotirasi bo'sh; eski test xabaridagi tugma bosilsa bot yiqilmaydi, "Bul soraw eskirdi" + bosh menyu (test: Task 6, `test_no_state_is_stale`).
3. **Ism kiritishdagi turli yozuvlar** — `ʻ ’ ‘ ʼ \`` apostroflari, ortiqcha bo'shliqlar, KATTA harflar, kirill va qoraqalpoq harflari, defisli ism to'g'ri normallashadi; raqam/emoji rad etiladi (test: Task 2, `test_normalize_name_*`).
4. **Kun chegarasi (vaqt zonasi)** — UTC 20:00 dan keyin tugallangan urinish Toshkent vaqti bo'yicha keyingi sana bilan ko'rsatiladi (Excel va "Meniń nátiyjelerim") (test: Task 2, `test_fmt_local_crosses_midnight`; Task 7, `test_excel_uses_tashkent_time`).
5. **Qayta topshirish** — "Meniń nátiyjelerim" har modulning **oxirgi** urinishini, Excel esa **barcha** urinishlarni vaqt bo'yicha tartibda ko'rsatadi (test: Task 5, `test_latest_attempts_returns_newest`; Task 7, `test_excel_lists_all_attempts_sorted`).

---

## Fayl tuzilmasi

```
keleshek-bot/
├─ bot/
│  ├─ __init__.py
│  ├─ __main__.py        # `python -m bot` → main.main()
│  ├─ config.py          # Settings, load_settings, normalize_db_url
│  ├─ names.py           # normalize_name
│  ├─ timeutil.py        # as_utc, to_local, fmt_local, local_date
│  ├─ scoring.py         # sof ball/natija funksiyalari
│  ├─ content.py         # dataclass'lar, load_content, validatsiya
│  ├─ db.py              # SQLAlchemy modellari, engine, init_db, Repo
│  ├─ session.py         # RunState: test jarayoni holat mashinasi
│  ├─ keyboards.py       # CallbackData'lar va klaviaturalar
│  ├─ render.py          # barcha xabar matnlari
│  ├─ excel.py           # build_results_workbook
│  ├─ handlers/
│  │  ├─ __init__.py     # build_router()
│  │  ├─ registration.py
│  │  ├─ menu.py         # menyu, about, my results, fallback
│  │  ├─ modules.py      # 4 modulni yurituvchi umumiy handler
│  │  └─ admin.py
│  └─ main.py            # build_dispatcher, create_web_app, run_polling, run_webhook, main
├─ content/
│  ├─ texts.json  career.json  confidence.json  quiz.json  story.json
│  └─ README.md
├─ tests/ (har modul uchun test_*.py; tests/fixtures/content/ — kichik, lekin to'g'ri kontent)
├─ docs/superpowers/specs/…  docs/superpowers/plans/…
├─ requirements.txt  requirements-dev.txt  pytest.ini
├─ .env.example  .gitignore  README.md
```

---

### Task 1: Loyiha asosi va konfiguratsiya

**Files:**
- Create: `requirements.txt`, `requirements-dev.txt`, `pytest.ini`, `.gitignore`, `.env.example`, `bot/__init__.py`, `bot/config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces:
  - `class ConfigError(Exception)`
  - `@dataclass(frozen=True) class Settings: bot_token: str; admin_ids: frozenset[int]; database_url: str; bot_mode: Literal["polling","webhook"]; webhook_secret: str | None; base_url: str | None; port: int`
  - `load_settings(env: Mapping[str, str]) -> Settings`
  - `normalize_db_url(url: str) -> str`

- [ ] **Step 1:** `git init` (spec va shu reja `docs/superpowers/specs/` va `docs/superpowers/plans/` da turgan bo'ladi — birinchi commit'ga kiradi); `.gitignore` (`.env`, `data/`, `__pycache__/`, `.venv/`, `.pytest_cache/`, `*.xlsx`); `requirements*.txt` va `pytest.ini` (Global Constraints'dagi qiymatlar); `.env.example` — barcha 7 ta o'zgaruvchi izohlar bilan (`BOT_MODE=polling`, `DATABASE_URL=sqlite+aiosqlite:///data/bot.db`, `PORT=8080`). Venv yaratib `pip install -r requirements-dev.txt -r requirements.txt`.

- [ ] **Step 2: Failing testlar**

```python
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
```

- [ ] **Step 3:** `pytest tests/test_config.py -v` → FAIL (import xatosi).
- [ ] **Step 4:** `bot/config.py` ni yozing. Qoidalar: `BOT_MODE` ∈ {polling, webhook} (boshqasi → ConfigError); `BASE_URL` bo'lmasa `RENDER_EXTERNAL_URL`; webhook rejimida `WEBHOOK_SECRET` (regex `^[A-Za-z0-9_-]{1,256}$` — Telegram talabi) va base_url majburiy; `DATABASE_URL` `normalize_db_url` dan o'tadi.
- [ ] **Step 5:** `pytest tests/test_config.py -v` → PASS.
- [ ] **Step 6:** Commit: `feat: project scaffold and settings`

---

### Task 2: Sof yordamchilar — ism, vaqt, ball hisoblash

**Files:**
- Create: `bot/names.py`, `bot/timeutil.py`, `bot/scoring.py`
- Test: `tests/test_names.py`, `tests/test_timeutil.py`, `tests/test_scoring.py`

**Interfaces:**
- Produces:
  - `normalize_name(raw: str) -> str | None`
  - `TASHKENT: ZoneInfo`; `as_utc(dt: datetime) -> datetime` (naive → UTC deb qabul qiladi); `to_local(dt) -> datetime`; `fmt_local(dt) -> str` (`"%d.%m.%Y %H:%M"`); `local_date(dt) -> date`
  - `class LevelLike(Protocol): key: str; min: int; max: int` va testlar uchun `@dataclass(frozen=True) class Level: key: str; min: int; max: int`
  - `level_for(score: int, levels: Sequence[T]) -> T` (`T` — `LevelLike`; Task 3 dagi `LevelContent` ham shu protokolga mos; topilmasa `ValueError`)
  - `@dataclass(frozen=True) class CareerResult: scores: dict[str, int]; top: list[str]; wide: bool` + `result_key` property: bitta bo'lsa `"ai"`, 2–3 ta teng bo'lsa `"ai+business"` (top tartibida), wide bo'lsa `"wide"`; `score` property = max ball
  - `career_result(answers: Sequence[str], direction_order: Sequence[str]) -> CareerResult`
  - `confidence_total(values: Sequence[int], reverse: Sequence[bool]) -> int`
  - `@dataclass(frozen=True) class StoryResult: scores: dict[str, int]; primary: str; secondary: str | None` (+ `score` property = primary ball)
  - `story_result(answers: Sequence[str], trait_order: Sequence[str]) -> StoryResult`
  - `score_bar(score: int, max_score: int = 8) -> str`

- [ ] **Step 1: Failing testlar**

```python
# test_names.py
@pytest.mark.parametrize("raw,expected", [
    ("  aysulu  ", "Aysulu"), ("AYSULU", "Aysulu"), ("ali-bek", "Ali-Bek"),
    ("Gulnoʻza", "Gulno'za"), ("Gulno’za", "Gulno'za"), ("Аружан", "Аружан"),
    ("ǵulayım", "Ǵulayım"), ("Ayşa   Nur", "Ayşa Nur"),
])
def test_normalize_name_valid(raw, expected): assert normalize_name(raw) == expected

@pytest.mark.parametrize("raw", ["", "A", "123", "Ays4lu", "😀😀", "-Aysulu", "Aysulu'", "a" * 41, "!!"])
def test_normalize_name_invalid(raw): assert normalize_name(raw) is None

# test_timeutil.py
def test_fmt_local_crosses_midnight():
    dt = datetime(2026, 12, 3, 20, 30, tzinfo=timezone.utc)
    assert fmt_local(dt) == "04.12.2026 01:30"
    assert local_date(dt) == date(2026, 12, 4)
def test_as_utc_naive(): assert as_utc(datetime(2026,1,1,5)).tzinfo == timezone.utc

# test_scoring.py
ORDER = ["languages","mobilography","confectionery","advertising","ai","business"]
def test_career_single_winner():
    r = career_result(["ai"]*5 + ["business"]*4 + ["languages"]*3, ORDER)
    assert r.top == ["ai"] and r.result_key == "ai" and r.score == 5 and not r.wide
    assert r.scores["confectionery"] == 0 and set(r.scores) == set(ORDER)
def test_career_tie_two_in_content_order():
    r = career_result(["business"]*4 + ["ai"]*4 + ["languages"]*4, ORDER)
    assert r.top == ["languages","ai","business"] and r.result_key == "languages+ai+business"
def test_career_more_than_three_tied_is_wide():
    r = career_result(["languages","mobilography","confectionery","advertising"]*3, ORDER)
    assert r.wide and r.result_key == "wide" and r.top == ["languages","mobilography","confectionery"]
def test_confidence_reverse():
    assert confidence_total([4,4,1,1], [False,True,False,True]) == 4+1+1+4
def test_level_bounds():
    levels = [Level("level_1",10,22), Level("level_2",23,31), Level("level_3",32,40)]
    assert level_for(22, levels).key == "level_1" and level_for(23, levels).key == "level_2"
    assert level_for(40, levels).key == "level_3"
    with pytest.raises(ValueError): level_for(41, levels)
TRAITS = ["leader","creator","researcher","helper"]
def test_story_primary_secondary():
    r = story_result(["creator","leader","creator","leader","helper","researcher"], TRAITS)
    assert r.primary == "leader" and r.secondary == "creator" and r.score == 2
def test_story_no_tie(): assert story_result(["helper"]*4+["leader"]*2, TRAITS).secondary is None
def test_score_bar(): assert score_bar(3) == "🟪🟪🟪⬜⬜⬜⬜⬜"
```

- [ ] **Step 2:** `pytest tests/test_names.py tests/test_timeutil.py tests/test_scoring.py -v` → FAIL.
- [ ] **Step 3:** Yozing. `normalize_name`: strip → ichki bo'shliqlarni bittaga → apostroflar `ʻ ’ ‘ ʼ \`` → `'` → uzunlik 2–40 → har belgi `str.isalpha()` yoki `" -'"` → kamida 2 harf → boshida/oxirida `-`/`'` yo'q → bo'shliq va defis bo'yicha bo'laklarning birinchi harfi katta, qolgani kichik. Teng holatda tartib — har doim `direction_order`/`trait_order` bo'yicha; teng holatda `secondary` — primary'dan keyingi birinchi teng xislat.
- [ ] **Step 4:** Testlar → PASS.
- [ ] **Step 5:** Commit: `feat: pure helpers for names, time and scoring`

---

### Task 3: Kontent modeli, yuklash va validatsiya

**Files:**
- Create: `bot/content.py`, `tests/fixtures/content/{texts,career,confidence,quiz,story}.json`
- Test: `tests/test_content.py`

**Interfaces:**
- Consumes: Task 2 dagi `level_for` mos bo'lishi uchun daraja obyektlarida `key/min/max`.
- Produces: `class ContentError(Exception)`; `load_content(directory: Path) -> Content`; quyidagi dataclass'lar (frozen) va **JSON sxemalari** — Task 4 aynan shularga moslab yozadi:

```text
texts.json      { "<key>": "<matn>", ... }   — REQUIRED_TEXTS dagi barcha kalitlar
career.json     { "title", "intro",
                  "directions": { "<dir_key>": {"name","description","strengths","steps":[3 ta],"inspiration"} } (6 ta, ORDER bo'yicha),
                  "wide": {"title","text"},
                  "questions": [ {"text", "options": [ {"text","direction"} ×4 ]} ×12 ] }
confidence.json { "title", "intro", "disclaimer",
                  "scale": [ {"label","value"} ×4 ]   (value'lar aynan {4,3,2,1}, shu tartibda),
                  "statements": [ {"text","reverse": bool} ×10 ],
                  "levels": [ {"key","min","max","title","text","tips":[3 ta]} ×3 ] }
quiz.json       { "title", "intro",
                  "questions": [ {"text","options":[4 ta str],"correct": 0..3,"explanation"} ×10 ],
                  "levels": [ {"key","min","max","title","text"} ×3 ] }
story.json      { "title", "intro",
                  "traits": { "<trait_key>": {"name","description","directions":[dir_key...],"tips":[2 ta]} } (4 ta),
                  "trait_order": [4 ta trait_key],
                  "scenes": [ {"text","options":[ {"text","trait","reaction"} ×3 ]} ×6 ] }
```

  `Content` atributlari: `texts: dict[str, str]`, `career: CareerContent`, `confidence: ConfidenceContent`, `quiz: QuizContent`, `story: StoryContent`; `Content.module(module_id) -> obj`; `CareerContent.direction_order: list[str]` (JSON'dagi tartib).

  `REQUIRED_TEXTS: dict[str, set[str]]` (kalit → majburiy `{placeholder}`lar):
  `welcome`, `ask_first_name`, `ask_last_name`, `invalid_name`, `registered{first_name}`, `welcome_back{first_name}`, `main_menu_title`, `btn_career`, `btn_confidence`, `btn_quiz`, `btn_story`, `btn_my_results`, `btn_about`, `btn_main_menu`, `btn_retry`, `btn_next`, `progress{current,total}`, `stale`, `use_buttons`, `correct`, `incorrect`, `correct_answer{answer}`, `my_results_title`, `not_taken`, `taken_at{date}`, `about`, `scores_title`, `secondary_trait`, `cmd_start_desc`, `cmd_menu_desc`, `admin_summary_title`, `admin_users{count}`, `admin_module_line{module,count}`, `admin_career_line{name,count}`, `admin_quiz_avg{avg}`, `admin_confidence_line{title,count}`, `admin_no_results`, `admin_file_caption`.

  `LevelContent` (confidence va quiz darajalari): `key, min, max, title, text, tips` (quiz'da `tips = []`).

- [ ] **Step 1:** Fixture kontentni yozing — sxemaga to'liq mos, minimal matnlar bilan (masalan `"Q1"`), lekin barcha son va muvozanat qoidalarini qanoatlantiradi.
- [ ] **Step 2: Failing testlar** — har biri fixture'ni nusxalab (`tmp_path`), bitta joyini buzadi va xato xabarida yo'l bo'lishini tekshiradi:

```python
def test_fixture_loads(): c = load_content(FIXTURE); assert len(c.career.questions) == 12
def test_career_direction_balance(broken):   # bitta option direction'ini boshqasiga almashtirish
    with pytest.raises(ContentError, match=r"career.json.*8"): ...
def test_career_unknown_direction(broken):   match=r"career.json: questions\[0\].options\[0\].direction"
def test_career_duplicate_direction_in_question(broken)
def test_quiz_correct_out_of_range(broken):  match=r"quiz.json: questions\[\d+\].correct"
def test_levels_gap(broken):                 # confidence levels 10–22, 24–31, 32–40
    match=r"confidence.json: levels"
def test_levels_overlap(broken)
def test_story_trait_balance(broken):        # biror xislat 6 marta → xato (ruxsat: 4 yoki 5)
def test_story_duplicate_trait_in_scene(broken)
def test_missing_text_key(broken):           match=r"texts.json: .*welcome_back"
def test_missing_placeholder(broken):        # registered matnidan {first_name} olib tashlash
def test_wrong_counts(broken):               # 11 ta career savoli, 3 ta quiz varianti, 9 ta statement
def test_invalid_json_reports_file(broken):  match=r"quiz.json"
```

- [ ] **Step 3:** `pytest tests/test_content.py -v` → FAIL.
- [ ] **Step 4:** `bot/content.py` ni yozing. Validatsiya qoidalari (spec 7, 9.2): sonlar (12×4, 10, 4-ballik shkala, 10×4, 6×3, 4 xislat, 3 ta `steps`, 3 ta `tips` confidence'da, 2 ta `tips` story'da); har yo'nalish aynan 8 marta; savol ichida yo'nalish/xislat takrorlanmaydi; har xislat 4 yoki 5 marta; `trait_order` — 4 xislat kalitining permutatsiyasi; story `traits[*].directions` — mavjud yo'nalishlar; daraja chegaralari butun diapazonni bo'shliqsiz va kesishmasdan qoplaydi (confidence 10–40, quiz 0–10); barcha matn maydonlari bo'sh emas; har bir savol xabari (savol + barcha variantlar) ≤ 3500 belgi. Barcha xatolar yig'ilib, bitta `ContentError` da qaytariladi (har biri `fayl: yo'l: sabab`).
- [ ] **Step 5:** Testlar → PASS.
- [ ] **Step 6:** Commit: `feat: content model with validation`

---

### Task 4: Haqiqiy kontent (qoraqalpoq tilida)

**Files:**
- Create: `content/texts.json`, `content/career.json`, `content/confidence.json`, `content/quiz.json`, `content/story.json`, `content/README.md`
- Test: `tests/test_real_content.py`

**Interfaces:**
- Consumes: Task 3 sxemalari va `load_content`.
- Produces: `content/` — production kontent.

**Manba va qoidalar (majburiy):**
- Faqat spec'ning **Ilova A** (taqdimot matni) va 7-bo'limi. Imlo va uslub — taqdimotdagidek (á, ó, ú, ı, ǵ, ń; "siz" emas, o'smirga iliq "sen" murojaati — `texts.json` va modul matnlarida bir xil).
- **Viktorinada** taqdimotda yo'q fakt, raqam, grant yoki tashkilot nomi **yo'q**. Har savolning to'g'ri javobi Ilova A dagi aniq gapga tayanadi; `explanation` o'sha g'oyani 1 gapda aytadi.
- **O'ziga ishonch:** 10 ta original tasdiq (klinik shkaladan nusxa emas), 4 tasi `reverse: true`; mavzular: o'z qobiliyatiga ishonch, xatoga munosabat, fikrini aytish, maqsad qo'yish, yangi narsani sinash. Darajalar: `level_1` 10–22, `level_2` 23–31, `level_3` 32–40; sarlavhalar spec 7.2 dagidek; `disclaimer` — spec 7.2 dagi izoh matni aynan.
- **Yo'nalish testi:** o'smir hayotidan vaziyatlar; har savolda 4 xil yo'nalish; yo'nalishlarning variantlardagi o'rni savoldan savolga aralash (A doim bir yo'nalish bo'lmasin).
- **Viktorina darajalari:** `quiz_low` 0–4, `quiz_mid` 5–7, `quiz_high` 8–10.
- **Hikoya:** 6 vaziyat (ertalab, o'qish/ish, muammo, jamoa, kutilmagan imkoniyat, kechki xulosa), 10 yildan keyingi kun; har variantning `reaction`i 1 gap.
- Anti-maqsadlar (spec 3): tashxisga o'xshash tamg'a yo'q; voyaga yetmaganlarga shaxsiy/nozik savol yo'q; erta turmush faqat umumiy bilim darajasida.
- `about` (Bot haqqında) — slayd 1, 2, 10 asosida 3–5 gap, muallif: psixolog Nurgalieva Zulfiya.
- `content/README.md` — o'zbek tilida: har fayl nima, maydonlar, validatsiya qoidalari (sonlar, muvozanat), tahrirlagandan keyin `pytest tests/test_real_content.py` bilan tekshirish.

- [ ] **Step 1: Failing test**

```python
CONTENT = Path(__file__).parent.parent / "content"
def test_real_content_valid(): load_content(CONTENT)
def test_disclaimer_exact():
    assert load_content(CONTENT).confidence.disclaimer.startswith("Bul test diagnoz emes")
def test_four_reverse_statements():
    assert sum(s.reverse for s in load_content(CONTENT).confidence.statements) == 4
```

Viktorina faktlari avtomatik tekshirilmaydi — Step 4 dan keyin implementer har savol uchun Ilova A dagi asos gapni commit xabariga emas, `content/README.md` ning "Viktorina manbalari" bo'limiga (savol raqami → slayd raqami) yozadi; reviewer shu ro'yxat bo'yicha tekshiradi.

- [ ] **Step 2:** `pytest tests/test_real_content.py -v` → FAIL (fayl yo'q).
- [ ] **Step 3:** Kontentni yozing (fayl-fayl, har biridan keyin `python -c "from bot.content import load_content; load_content(__import__('pathlib').Path('content'))"`).
- [ ] **Step 4:** Testlar → PASS.
- [ ] **Step 5:** Commit: `content: karakalpak texts for all modules`

---

### Task 5: Baza qatlami

**Files:**
- Create: `bot/db.py`
- Test: `tests/test_db.py`

**Interfaces:**
- Consumes: `timeutil.as_utc`.
- Produces:
  - Modellar: `User(tg_id: BigInteger PK autoincrement=False, first_name, last_name, username | None, created_at: DateTime(timezone=True))`; `Attempt(id: BigInteger().with_variant(Integer, "sqlite") PK autoincrement, tg_id: BigInteger FK users.tg_id, module: String(20), result_key: String(64), score: Integer | None, details: JSON, finished_at: DateTime(timezone=True))`
  - `make_engine(url: str) -> AsyncEngine` — Postgres uchun `pool_size=5, max_overflow=0, pool_pre_ping=True`; SQLite fayl yo'li bo'lsa ota-papkani yaratadi.
  - `async init_db(engine) -> None` (`create_all`)
  - `class Repo(sessionmaker: async_sessionmaker)`:
    - `async get_user(tg_id: int) -> User | None`
    - `async create_user(tg_id: int, first_name: str, last_name: str, username: str | None) -> User` (mavjud bo'lsa ism/familiya/username yangilanadi)
    - `async save_attempt(tg_id: int, module: str, result_key: str, score: int | None, details: dict) -> Attempt` (`finished_at = now UTC`)
    - `async latest_attempts(tg_id: int) -> dict[str, Attempt]`
    - `async all_users() -> list[User]` (created_at bo'yicha)
    - `async all_attempts() -> list[Attempt]` (finished_at bo'yicha o'sish tartibida)
  - O'qilgan barcha `datetime`lar `as_utc` dan o'tib qaytadi (SQLite tz saqlamaydi).

- [ ] **Step 1: Failing testlar** (fixture: `sqlite+aiosqlite:///{tmp_path}/t.db`, `init_db`):

```python
async def test_create_and_get_user_bigint(repo):
    await repo.create_user(7_000_000_001, "Aysulu", "Bekmuratova", None)
    u = await repo.get_user(7_000_000_001)
    assert u.first_name == "Aysulu" and u.created_at.tzinfo is not None
async def test_create_user_twice_updates(repo)
async def test_latest_attempts_returns_newest(repo):
    # bir modulga ikkita urinish (ikkinchisi keyinroq) → latest = ikkinchisi; boshqa modul yo'q
async def test_all_attempts_sorted(repo)
async def test_details_roundtrip(repo):  # {"scores": {"ai": 5}, "answers": ["ai"]} aynan qaytadi
```

- [ ] **Step 2:** `pytest tests/test_db.py -v` → FAIL.
- [ ] **Step 3:** `bot/db.py` ni yozing. Vaqtni testlarda boshqarish uchun `save_attempt` ichida `now: Callable[[], datetime]` — `Repo.__init__(sessionmaker, now=lambda: datetime.now(timezone.utc))`.
- [ ] **Step 4:** Testlar → PASS.
- [ ] **Step 5:** Commit: `feat: database models and repository`

---

### Task 6: Test jarayoni holati, klaviaturalar va xabar matnlari

**Files:**
- Create: `bot/session.py`, `bot/keyboards.py`, `bot/render.py`, `tests/conftest.py` (`real_content` fixture — `load_content(<repo>/content)`, session scope)
- Test: `tests/test_session.py`, `tests/test_render.py`

**Interfaces:**
- Consumes: `Content` (Task 3), `scoring.*` (Task 2), `Attempt` (Task 5), `timeutil.fmt_local`.
- Produces:
  - `session.py`:
    - `@dataclass class RunState: module: str; run_id: str; index: int = 0; answers: list = field(default_factory=list); awaiting_next: bool = False` + `to_dict()`, `@classmethod from_dict(d: dict | None) -> RunState | None`
    - `new_run(module: str) -> RunState` (`run_id = secrets.token_hex(3)`)
    - `classify(state: RunState | None, module: str, run_id: str, q: int, kind: Literal["answer","next"]) -> Literal["ok","duplicate","stale"]` — state yo'q yoki module/run_id mos emas → `stale`; run_id mos, lekin `q != state.index` yoki `kind` holatga mos emas (`answer` + `awaiting_next`, yoki `next` + not `awaiting_next`) → `duplicate`; aks holda `ok`
    - `apply_answer(state, value) -> RunState` — `quiz`/`story` da `awaiting_next=True`; `career`/`confidence` da `index += 1`
    - `apply_next(state) -> RunState` — `index += 1`, `awaiting_next=False`
    - `is_complete(state, total: int) -> bool`
    - `compute_result(content, state) -> tuple[str, int | None, dict]` → `(result_key, score, details)`; `details` formati: career `{"scores", "answers"}`; confidence `{"answers", "total"}`; quiz `{"answers", "correct"}`; story `{"scores", "answers", "secondary"}`
  - `keyboards.py`: `MenuCB(prefix="m", action: str)` — action ∈ modul ID'lari, `results`, `about`, `home`; `AnswerCB(prefix="a", module, run, q: int, opt: int)`; `NextCB(prefix="n", module, run, q: int)`; `main_menu_kb(texts)`, `letters_kb(module, run, q, n)` (A–D bir qatorda), `scale_kb(module, run, q, labels)` (har biri alohida qatorda, `opt` = shkala indeksi), `next_kb(texts, module, run, q)`, `result_kb(texts, module)` (`🔁` → `MenuCB(module)`, `🏠` → `MenuCB("home")`), `my_results_kb(texts, missing: list[str])`, `home_kb(texts)`. Har bir savol klaviaturasida oxirgi qator — `btn_main_menu`.
  - `render.py` (barchasi `str` qaytaradi, kontent va ismlar `html.escape`): `render_question(content, state)`, `render_quiz_feedback(content, q, chosen)`, `render_story_reaction(content, q, chosen)`, `render_result(content, module, result_key, score, details) -> str` (modul bo'yicha tarmoqlanadi; career — kartochka(lar) + `scores_title` + 6 ta `score_bar` qatori; confidence — daraja + tips + `disclaimer`; quiz — `"{correct}/10"` + daraja; story — asosiy xislat + mos yo'nalishlar nomlari + tips, `secondary` bo'lsa `secondary_trait` + uning nomi), `result_title(content, module, result_key) -> str` (career teng holat → nomlar `", "` bilan; `wide` → `career.wide.title`), `render_my_results(content, latest: dict[str, Attempt]) -> str`, `render_admin_summary(content, users, attempts) -> str` (spec 8: foydalanuvchilar soni; har modul bo'yicha urinishlar soni; yo'nalish testida har yo'nalish necha marta natija bo'lgani — teng holatlarda har bir `top` yo'nalishi hisoblanadi, `wide` alohida qator `career.wide.title` bilan; viktorina o'rtacha balli 1 xona aniqlikda; o'ziga ishonch darajalari taqsimoti).

- [ ] **Step 1: Failing testlar**

```python
# test_session.py
def test_duplicate_tap_is_ignored():
    s = new_run("career"); assert classify(s, "career", s.run_id, 0, "answer") == "ok"
    s = apply_answer(s, "ai")
    assert classify(s, "career", s.run_id, 0, "answer") == "duplicate"
    assert s.answers == ["ai"] and s.index == 1
def test_no_state_is_stale(): assert classify(None, "quiz", "abc123", 0, "answer") == "stale"
def test_other_run_is_stale():
    s = new_run("quiz"); assert classify(s, "quiz", "zzzzzz", 0, "answer") == "stale"
def test_quiz_requires_next_before_answer():
    s = apply_answer(new_run("quiz"), 2)
    assert classify(s, "quiz", s.run_id, 0, "answer") == "duplicate"
    assert classify(s, "quiz", s.run_id, 0, "next") == "ok"
    assert apply_next(s).index == 1
def test_roundtrip_dict(): s = new_run("story"); assert RunState.from_dict(s.to_dict()) == s
def test_compute_result_confidence(real_content):
    # barcha javoblar shkala indeksi 0 ("Tolıq kelisemen"=4) → total = 6*4 + 4*1 = 28 → level_2
def test_compute_result_quiz_counts_correct(real_content)

# test_render.py (haqiqiy kontent bilan)
def test_all_questions_fit(real_content):     # har modul, har savol: len(render_question) <= 4096
def test_all_results_fit(real_content):       # har yo'nalish, har 2/3 talik teng kombinatsiya, wide,
                                              # har daraja, har xislat ± secondary: len <= 4096
def test_admin_summary_counts(real_content):  # 2 user; career: ai, ai+business; quiz: 6 va 9; confidence: level_2
                                              # → users 2; ai 2, business 1; o'rtacha 7.5; level_2 sarlavhasi 1
def test_my_results_escapes_title(real_content)  # html.escape kontentga qo'llanganini tekshirish
def test_progress_shown(real_content):        # render_question career 3-savol → "3/12" bor
def test_my_results_marks_missing(real_content)  # faqat quiz topshirilgan → qolgan 3 tasi uchun not_taken
def test_result_title_tie(real_content):      # "ai+business" → "<ai nomi>, <business nomi>"
```

- [ ] **Step 2:** `pytest tests/test_session.py tests/test_render.py -v` → FAIL.
- [ ] **Step 3:** Uchala faylni yozing. Javob qiymatlari `state.answers` ga: career — yo'nalish kaliti; confidence — shkala indeksi (0–3, `scale[i].value` orqali ballga aylanadi); quiz — tanlangan indeks; story — xislat kaliti. `callback_data` ≤ 64 bayt ekanini `test_session` da eng uzun holat (`confidence`, q=9) bilan tekshiring.
- [ ] **Step 4:** Testlar → PASS.
- [ ] **Step 5:** Commit: `feat: run state machine, keyboards and message rendering`

---

### Task 7: Excel hisobot

**Files:**
- Create: `bot/excel.py`
- Test: `tests/test_excel.py`

**Interfaces:**
- Consumes: `User`, `Attempt`, `Content`, `render.result_title`, `timeutil.fmt_local/local_date`.
- Produces: `build_results_workbook(content: Content, users: list[User], attempts: list[Attempt]) -> bytes`; `results_filename(now: datetime) -> str` → `natijalar_YYYY-MM-DD.xlsx` (Toshkent sanasi).

Varaqlar (nomlari aynan): `Paydalanıwshılar`, `Jónelis testi`, `Ózińe isenim`, `Viktorina`, `Keleshektegi bir kún`.
- `Paydalanıwshılar`: `Atı | Familiyası | Telegram username | Dizimnen ótken sána | Tapsırılǵan modullar` (oxirgisi — tugallangan **turli** modullar soni; username bo'lmasa bo'sh katak, bor bo'lsa `@` bilan).
- Modul varaqlari umumiy ustunlar: `Atı | Familiyası | Sána-waqıt | Nátiyje | Ball`; `Jónelis testi` ga qo'shimcha 6 ustun (yo'nalish nomlari, kontent tartibida, `details.scores` dan); `Keleshektegi bir kún` ga 4 ustun (xislat nomlari, `trait_order` tartibida). `Nátiyje` = `result_title`.
- Sarlavha qatori qalin, `freeze_panes = "A2"`, ustun kengligi ≈ eng uzun qiymat + 2 (maks. 50).

- [ ] **Step 1: Failing testlar** (`openpyxl.load_workbook(BytesIO(data))`):

```python
def test_sheet_names(...)
def test_excel_lists_all_attempts_sorted(...):  # 1 foydalanuvchi, career'ga 2 urinish (teskari tartibda berilgan) → 2 qator, vaqt bo'yicha
def test_excel_uses_tashkent_time(...):          # finished_at 2026-12-03 20:30 UTC → "04.12.2026 01:30"
def test_career_score_columns(...)               # 6 ta yo'nalish ustuni va qiymatlari
def test_empty_module_sheet_has_header_only(...)
def test_username_blank_when_missing(...)
def test_results_filename(): assert results_filename(datetime(2026,12,3,20,30,tzinfo=timezone.utc)) == "natijalar_2026-12-04.xlsx"
```

- [ ] **Step 2:** `pytest tests/test_excel.py -v` → FAIL.
- [ ] **Step 3:** `bot/excel.py` ni yozing (`Workbook()` → `BytesIO` → `bytes`).
- [ ] **Step 4:** Testlar → PASS.
- [ ] **Step 5:** Commit: `feat: excel results export`

---

### Task 8: Telegram handlerlari

**Files:**
- Create: `bot/handlers/__init__.py`, `bot/handlers/registration.py`, `bot/handlers/menu.py`, `bot/handlers/modules.py`, `bot/handlers/admin.py`
- Test: `tests/test_handlers_wiring.py`

**Interfaces:**
- Consumes: hammasi (Task 2–7). Handlerlar `repo: Repo`, `content: Content`, `settings: Settings` ni aiogram workflow data orqali oladi (`dp["repo"] = …`).
- Produces: `build_router() -> Router` (registration → admin → modules → menu tartibida, fallback eng oxirida). `class IsRegistered(Filter)` — `repo.get_user` orqali tekshiradi va `{"user": User}` qaytaradi; admin, modules va menu routerlarining barcha handlerlariga qo'yiladi (shunda ro'yxatdan o'tmagan foydalanuvchining tugma bosishi fallback'ga tushadi). FSM holatlari: `Registration.first_name`, `Registration.last_name`, `ModuleRun.active` (`data["run"] = RunState.to_dict()`).

**Xatti-harakat (spec 6, 7, 8):**
- `/start`: holatni tozalaydi. Foydalanuvchi bor → `welcome_back` + bosh menyu (yangi xabar). Yo'q → `welcome` + `ask_first_name`, holat `Registration.first_name`. Ro'yxatdan o'tish paytidagi `/start` — qaytadan boshlaydi.
- Ism/familiya: `normalize_name`; `None` → `invalid_name` (holat o'zgarmaydi). Familiyadan keyin `repo.create_user(..., username=from_user.username)` → `registered` + bosh menyu.
- Ro'yxatdan o'tmagan foydalanuvchining **har qanday** boshqa xabari yoki tugma bosishi → (callback bo'lsa `answer()`) + `welcome` + `ask_first_name`, holat `Registration.first_name`.
- `/menu`: holatni tozalaydi, bosh menyu (yangi xabar).
- `MenuCB(home)`: holatni tozalaydi, xabarni bosh menyuga tahrirlaydi. `MenuCB(about)` → `about` + `home_kb`. `MenuCB(results)` → `render_my_results` + `my_results_kb`.
- `MenuCB(<modul>)`: `new_run`, holat `ModuleRun.active`, xabarni birinchi savolga tahrirlaydi (`intro` + birinchi savol).
- `AnswerCB` / `NextCB`: `classify` → `stale`: `callback.answer(texts["stale"], show_alert=True)` + holatni tozalash + yangi xabarda bosh menyu; `duplicate`: `callback.answer()` va boshqa hech narsa; `ok`: `apply_answer`/`apply_next` → quiz: `render_quiz_feedback` + `next_kb`; story: `render_story_reaction` + `next_kb`; boshqalar yoki `next`dan keyin: `is_complete` bo'lsa yakunlash, aks holda keyingi savol.
- Yakunlash: `compute_result` → `repo.save_attempt` → holatni tozalash → `render_result` + `result_kb`.
- `ModuleRun.active` holatida matn yuborilsa → `use_buttons` (holat saqlanadi). Ro'yxatdan o'tgan foydalanuvchining boshqa har qanday matni → bosh menyu.
- `/natijalar` faqat `message.from_user.id in settings.admin_ids` (filter); admin bo'lmasa — oddiy fallback (bosh menyu). Urinish yo'q → `admin_no_results`. Aks holda `render_admin_summary` + `BufferedInputFile(build_results_workbook(...), results_filename(now))`, caption `admin_file_caption`.
- Har bir callback oxirida `callback.answer()`. `edit_text` da `TelegramBadRequest` ("message is not modified") e'tiborsiz qoldiriladi; xabarni tahrirlab bo'lmasa (eski xabar) — yangi xabar yuboriladi. Umumiy yordamchi: `async def show(callback, text, kb)`.

- [ ] **Step 1: Failing test**

```python
def test_router_builds_and_registers_all():
    r = build_router()
    names = {h.callback.__name__ for obs in (r.message, r.callback_query) for h in obs.handlers}
    # + sub_router'lar: rekursiv yig'ing
    for expected in ["cmd_start", "got_first_name", "got_last_name", "cmd_menu", "on_menu",
                     "on_answer", "on_next", "text_during_run", "cmd_results", "fallback_message", "fallback_callback"]:
        assert expected in names
```

- [ ] **Step 2:** `pytest tests/test_handlers_wiring.py -v` → FAIL.
- [ ] **Step 3:** Handlerlarni yozing (nomlar testdagidek).
- [ ] **Step 4:** `pytest -v` (butun to'plam) → PASS.
- [ ] **Step 5:** Commit: `feat: telegram handlers`

---

### Task 9: Ishga tushirish (polling/webhook, /health) va README

**Files:**
- Create: `bot/main.py`, `bot/__main__.py`, `README.md`
- Test: `tests/test_main.py`

**Interfaces:**
- Consumes: `load_settings`, `load_content`, `make_engine`, `init_db`, `Repo`, `build_router`.
- Produces:
  - `build_dispatcher(settings, repo, content) -> Dispatcher` (`MemoryStorage`, `dp["settings"|"repo"|"content"]`, `build_router()`)
  - `create_web_app(bot: Bot, dp: Dispatcher, webhook_secret: str) -> web.Application` — `GET /health` → `200`, matn `OK`; `POST /webhook` → aiogram `SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=webhook_secret)`; `setup_application(app, dp, bot=bot)`. **Webhook o'rnatmaydi** (tarmoqsiz testlanadi).
  - `async run_polling(settings, bot, dp)` — `delete_webhook()` → `start_polling`.
  - `run_webhook(settings, bot, dp)` — `create_web_app` + `on_startup`: `bot.set_webhook(f"{base_url}/webhook", secret_token=..., allowed_updates=dp.resolve_used_update_types())`; `web.run_app(app, host="0.0.0.0", port=settings.port)`.
  - `main()` — `load_dotenv()` → `load_settings(os.environ)` → `load_content(Path("content"))` (xato bo'lsa aniq xabar bilan chiqish) → engine + `init_db` → `Bot(token, default=DefaultBotProperties(parse_mode="HTML"))` → `set_my_commands` (`start`, `menu`; tavsiflar `texts["cmd_start_desc"]`, `texts["cmd_menu_desc"]`) → rejim bo'yicha.

- [ ] **Step 1: Failing testlar**

```python
async def test_health(aiohttp_client):
    bot = Bot("123456:TEST"); dp = Dispatcher()
    client = await aiohttp_client(create_web_app(bot, dp, "sekret"))
    r = await client.get("/health"); assert r.status == 200 and await r.text() == "OK"
async def test_webhook_rejects_wrong_secret(aiohttp_client):
    ... r = await client.post("/webhook", json={"update_id": 1},
                              headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"})
    assert r.status == 401
def test_build_dispatcher_has_data(tmp_path): ...  # dp["content"] va dp["repo"] mavjud
```

- [ ] **Step 2:** `pytest tests/test_main.py -v` → FAIL.
- [ ] **Step 3:** `bot/main.py`, `bot/__main__.py` ni yozing.
- [ ] **Step 4:** `pytest -v` → PASS. Qo'shimcha: `python -c "import bot.main"` xatosiz.
- [ ] **Step 5:** `README.md` (o'zbek tilida), bo'limlar:
  1. Lokal ishga tushirish: BotFather'dan token; `.env` (`.env.example` dan); o'z Telegram ID'sini bilish (masalan @userinfobot); `pip install`; `python -m bot`; testlar.
  2. Supabase: yangi loyiha → **Connect** → **Session pooler** URI ni olish → `DATABASE_URL` (parolni qo'yish; `postgresql://` prefiksi avtomatik `+asyncpg` ga o'giriladi). Transaction pooler (6543) ishlatilmasin.
  3. Render: (kerak bo'lsa yangi Hobby workspace) → New → Web Service → GitHub repo → Runtime Python, Build `pip install -r requirements.txt`, Start `python -m bot`, **Instance Type: Free** → Environment: `BOT_TOKEN`, `ADMIN_IDS` (dasturchi va buyurtmachi ID'lari), `DATABASE_URL`, `BOT_MODE=webhook`, `WEBHOOK_SECRET` (tasodifiy, `A-Z a-z 0-9 _ -`), `PYTHON_VERSION=3.12.8`; Health Check Path `/health`.
  4. cron-job.org: har 10 daqiqada `GET https://<servis>.onrender.com/health`.
  5. Cheklovlar: 750 soat/oy faqat bitta doim uyg'oq servisga yetadi; Supabase 7 kun faolsizlikda pauza → dashboard'da Resume; redeploy paytida tugallanmagan testlar yo'qoladi.
  6. Kontentni tahrirlash → `content/README.md`.
- [ ] **Step 6:** Commit: `feat: entrypoint with polling/webhook and health check; README`

---

### Task 10: Qo'lda qabul qilish va deploy (foydalanuvchi bajaradi)

Subagent vazifasi emas — haqiqiy token va akkauntlar kerak. Implementer tugatgach, quyidagi ro'yxatni foydalanuvchiga beradi.

- [ ] Lokal (`BOT_MODE=polling`, SQLite): `/start` → ism `aysulu`, familiya `bekmuratova` → "Aysulu" bilan salomlashadi; har 4 modulni oxirigacha o'tish; viktorinada xato javob → izoh chiqadi; test o'rtasida matn yozish → `use_buttons`; javob tugmasini tez ikki marta bosish → savol o'tkazib yuborilmaydi; test o'rtasida botni to'xtatib qayta ishga tushirib, eski tugmani bosish → "Bul soraw eskirdi" + menyu; "Meniń nátiyjelerim"; `/natijalar` → hisobot + Excel (Excel'ni ochib tekshirish); admin bo'lmagan akkauntdan `/natijalar` → menyu.
- [ ] Supabase + Render deploy (README 2–4), cron-job.org.
- [ ] Render'da: telefondan `/start` va bitta to'liq modul; Supabase **Table Editor**da `users`/`attempts` yozuvlari; Render'da **Manual Deploy** → natijalar saqlanib qolganini tekshirish.
- [ ] 20+ daqiqa kutib, bot darhol javob berayotganini tekshirish (cron ishlayapti).
- [ ] Buyurtmachining Telegram ID'sini `ADMIN_IDS` ga qo'shish, unga bot havolasini va "matnlarni tekshirib bering" iltimosini yuborish.
