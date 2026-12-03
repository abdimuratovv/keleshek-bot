# Kontent fayllari (`content/`)

Botdagi foydalanuvchiga ko'rinadigan **barcha matnlar** shu papkada, qoraqalpoq tilida (lotin yozuvi, taqdimot imlosi: á, ó, ú, ı, ǵ, ń). Matnni o'zgartirish uchun Python kodiga tegish shart emas: JSON faylni tahrirlang va botni qayta ishga tushiring.

Bot ishga tushganda barcha fayllar tekshiriladi (validatsiya). Xato bo'lsa, bot ishga tushmaydi va har bir xatoni `<fayl>: <yo'l>: <sabab>` ko'rinishida chiqaradi.

## Umumiy qoidalar

- Fayllar UTF-8 kodlashda, to'g'ri JSON bo'lishi kerak (qo'shtirnoqlar, vergullar). Matn ichida qo'shtirnoq kerak bo'lsa, `«...»` ishlating.
- Matnlar **oddiy matn**: HTML teglar (`<b>` va h.k.) yozmang — bot ularni o'zi qo'yadi va matnni ekranlaydi.
- Yangi qator — `\n`.
- `{...}` jingalak qavslar faqat `texts.json` dagi belgilangan o'rinlarda (masalan, `{first_name}`) ishlatiladi; boshqa joyda jingalak qavs yozmang.
  - Har bir kalitda faqat quyidagi jadvalda ko'rsatilgan o'zgaruvchilar bo'lishi mumkin, oddiy `{nom}` ko'rinishida. Notanish nom (`{ism}`), raqamli yoki bo'sh qavs (`{0}`, `{}`), `{first_name.upper}`, `{count:>3}` kabi yozuvlar validatsiyadan o'tmaydi.
- Murojaat: ro'yxatdan o'tish matnlari (`welcome`, `ask_first_name`, `ask_last_name`, `invalid_name`, `registered`, `welcome_back`) — hurmat shaklida ("siz"); qolgan barcha matnlar — iliq "sen" shaklida.
- Bitta xabar matni 3500 belgidan oshmasligi kerak (Telegram chegarasi 4096).

## `texts.json` — interfeys matnlari

Oddiy `"kalit": "matn"` lug'ati. Barcha kalitlar majburiy. Ba'zi matnlarda o'zgaruvchi (placeholder) bo'lishi shart:

| Kalit | Majburiy o'zgaruvchi | Qayerda |
|---|---|---|
| `welcome`, `ask_first_name`, `ask_last_name`, `invalid_name` | — | ro'yxatdan o'tish |
| `registered`, `welcome_back` | `{first_name}` | ro'yxatdan o'tgach / qaytganda |
| `main_menu_title`, `btn_*` | — | bosh menyu va tugmalar |
| `progress` | `{current}`, `{total}` | savol raqami (masalan `3/12`) |
| `stale` | — | eski tugma bosilganda |
| `use_buttons` | — | test paytida matn yozilganda |
| `correct`, `incorrect` | — | viktorina javobidan keyin |
| `correct_answer` | `{answer}` | viktorinada to'g'ri javob |
| `my_results_title`, `not_taken` | — | "Meniń nátiyjelerim" |
| `taken_at` | `{date}` | natija sanasi |
| `about` | — | "Bot haqqında" |
| `scores_title` | — | yo'nalish testida ballar diagrammasi sarlavhasi |
| `primary_trait` | — | hikoya-o'yin natijasi: asosiy xislat nomidan oldingi sarlavha ("Seniń kúshli tárepiń:") |
| `trait_directions` | — | hikoya-o'yin natijasi: xislatga mos yo'nalishlar ro'yxati sarlavhasi |
| `secondary_trait` | — | hikoya-o'yinda qo'shimcha xislat |
| `cmd_start_desc`, `cmd_menu_desc` | — | Telegram buyruqlari tavsifi |
| `admin_summary_title`, `admin_no_results`, `admin_file_caption` | — | admin hisoboti |
| `admin_users` | `{count}` | admin: foydalanuvchilar soni |
| `admin_module_line` | `{module}`, `{count}` | admin: modul bo'yicha urinishlar |
| `admin_career_line` | `{name}`, `{count}` | admin: yo'nalish natijalari |
| `admin_quiz_avg` | `{avg}` | admin: viktorina o'rtacha balli |
| `admin_confidence_line` | `{title}`, `{count}` | admin: o'ziga ishonch darajalari |
| `xlsx_sheet_users`, `xlsx_sheet_career`, `xlsx_sheet_confidence`, `xlsx_sheet_quiz`, `xlsx_sheet_story` | — | admin Excel faylidagi varaqlar (sheet) nomlari: foydalanuvchilar va 4 ta modul |
| `xlsx_col_first_name`, `xlsx_col_last_name`, `xlsx_col_username`, `xlsx_col_registered`, `xlsx_col_modules` | — | Excel: "foydalanuvchilar" varag'i ustun sarlavhalari (ism, familiya, username, ro'yxatdan o'tgan sana, topshirilgan modullar soni) |
| `xlsx_col_datetime`, `xlsx_col_result`, `xlsx_col_score` | — | Excel: modul varaqlari ustun sarlavhalari (sana-vaqt, natija, ball); yo'nalish/xislat ustunlari nomi `career.json`/`story.json` dagi `name` dan olinadi |

Excel varaq nomlari (`xlsx_sheet_*`) uchun qo'shimcha qoida: **31 belgidan oshmasin** va `[ ] : * ? / \` belgilarini o'z ichiga olmasin (Excel cheklovi).

## `career.json` — "Saǵan qaysı jónelis say?" (kasbiy yo'nalish testi)

- `title`, `intro` — modul nomi va kirish matni.
- `directions` — aynan 6 ta kalit: `languages`, `mobilography`, `confectionery`, `advertising`, `ai`, `business`. Har birida:
  - `name` — yo'nalish nomi; `description` — tavsif (3–4 gap); `strengths` — kuchli tomonlar;
  - `steps` — **aynan 3 ta** "birinchi qadam" maslahati; `inspiration` — taqdimot g'oyasiga bog'lovchi gap.
  - Natijalar va ballar diagrammasi shu fayldagi tartibda ko'rsatiladi.
- `wide` — `title`, `text`: 3 tadan ko'p yo'nalish teng ball olganda chiqadigan maxsus natija.
- `questions` — **aynan 12 ta** savol; har birida `text` va **aynan 4 ta** `options` (`text` + `direction`).
  - Bitta savolda bir yo'nalish ikki marta bo'lmaydi.
  - Muvozanat: 48 variantda har bir yo'nalish **aynan 8 marta** uchraydi.
  - Variantlar tartibini savoldan savolga aralashtiring (A doim bir yo'nalish bo'lmasin).

## `confidence.json` — "Ózińe isenim" (o'ziga ishonch so'rovnomasi)

- `title`, `intro` (kirishda "Durıs yamasa nadurıs juwap joq" bo'lishi kerak), `disclaimer` — har natija oxiridagi "bu tashxis emas" izohi.
- `scale` — aynan 4 ta javob: `label` + `value`; qiymatlar aynan `4, 3, 2, 1` tartibida.
- `statements` — **aynan 10 ta** tasdiq: `text` + `reverse` (`true` bo'lsa ball teskari hisoblanadi: 4↔1, 3↔2). Hozir 4 tasi teskari (2, 5, 7, 9-tasdiqlar).
- `levels` — aynan 3 ta daraja: `key`, `min`, `max`, `title`, `text`, `tips` (**aynan 3 ta**). Chegaralar 10–40 oralig'ini bo'shliqsiz va kesishmasdan qoplashi kerak (hozir: `level_1` 10–22, `level_2` 23–31, `level_3` 32–40).
- Natija matnlari tashxisga o'xshamasligi, doim qo'llab-quvvatlovchi bo'lishi kerak.

## `quiz.json` — Viktorina

- `title`, `intro`.
- `questions` — **aynan 10 ta**: `text`, `options` (**aynan 4 ta** matn), `correct` — to'g'ri variant raqami **0 dan boshlab** (0 = A, 1 = B, 2 = C, 3 = D), `explanation` — 1 gaplik izoh.
- `levels` — aynan 3 ta: `key`, `min`, `max`, `title`, `text`; 0–10 oralig'ini qoplaydi (hozir: `quiz_low` 0–4, `quiz_mid` 5–7, `quiz_high` 8–10).
- Savollar faqat taqdimot matniga (spec, Ilova A) tayanadi: taqdimotda yo'q fakt, raqam, grant, tashkilot yoki sayt nomi qo'shilmaydi. Yangi savol qo'shsangiz, uning manbasini quyidagi ro'yxatga yozing.

## `story.json` — "Keleshektegi bir kún" (hikoya-o'yin)

- `title`, `intro`.
- `traits` — aynan 4 ta kalit: `leader`, `creator`, `researcher`, `helper`. Har birida `name`, `description`, `directions` (mos yo'nalish kalitlari ro'yxati, bo'sh emas), `tips` (**aynan 2 ta**).
- `trait_order` — 4 ta xislatning tartibi; teng ball bo'lsa, shu tartibda birinchisi asosiy natija bo'ladi.
- `scenes` — **aynan 6 ta** vaziyat; har birida `text` va **aynan 3 ta** `options` (`text`, `trait`, `reaction` — tanlovdan keyingi 1 gaplik davom).
  - Bitta vaziyatda bir xislat ikki marta bo'lmaydi.
  - Muvozanat: 18 variantda har bir xislat **4 yoki 5 marta** uchraydi.

## Tahrirlagandan keyin tekshirish

Loyiha papkasida:

```
.venv/Scripts/python -m pytest tests/test_real_content.py tests/test_render.py
```

`test_real_content.py` kontent tuzilishini, `test_render.py` esa tayyor xabarlar (kirish matni bilan birinchi savol, natijalar) Telegram chegarasiga sig'ishini tekshiradi. Barcha testlar `passed` bo'lsa, kontent to'g'ri. Xato bo'lsa, chiqqan xabarda qaysi fayl va qaysi joy (masalan `quiz.json: questions[3].correct`) noto'g'ri ekani yoziladi.

## Viktorina manbalari

Har bir savolning to'g'ri javobi taqdimotning (spec, Ilova A) quyidagi gapiga tayanadi:

| Savol | To'g'ri javob | Slayd | Taqdimotdagi asos gap |
|---|---|---|---|
| 1 | B — Ilim, texnologiya, injeneriya hám matematika | 3, 7 | "STEM pánleri (ilim, texnologiya, injeneriya hám matematika)"; "STEM (Science, Technology, Engineering, and Mathematics)" |
| 2 | D — Keń kólemli stipendiyalar, onlayn kurslar hám grantlar | 3 | "qızlar ushın IT tarawı, STEM pánleri ... hám shet tillerin úreniw boyınsha keń kólemli stipendiyalar, onlayn kurslar hám grantlar jaratılmaqta" |
| 3 | C — Jurnalistika (ro'yxatda yo'q) | 5 | "Bul tiykarǵı 6 jónelis": Shet tillerin úyreniw, Mobilografiya, Kondıter tarawı, Reklama jónelisi, Jasalma ıntellekt, Jeke biznes |
| 4 | A — Startap joybarları, biznes hám mámleketlik basqarıw orınlarında | 4 | "startap joybarları, biznes hám mámleketlik basqarıw orınlarında da ózleriniń basshılıq qábiletlerin kórsetip atır" |
| 5 | C — STEM-degi belsendilikti arttırıw, grantlar, mentorlıq hám kás-ónerlerge oqıtıw arqalı | 6 | "STEM tarawlarındaǵı belsendiligin arttırıw, arnawlı grantlar ajıratıw, mentorlıq sistemasın jolǵa qoyıw hám zamanagóy kás-ónerlerge oqıtıw arqalı ámelge asırıladı" |
| 6 | B — Jámiyettiń intellektual potencialın | 7 | "STEM ... tarawlarında gender teńligine erisiw jámiyettiń intellektual potencialın arttıradı" |
| 7 | D — Turaqlı rawajlanıwdıń hám innovaciyalıq ósiwdiń | 10 | "bul tek ǵana ádalatlılıq prinspi emes, bálki turaqlı rawajlanıwdıń hám innovaciyalıq ósiwdiń kepili bolıp tabıladı" |
| 8 | A — Kadrlar jetispewshiligin saplastırıwǵa | 8 | "miynet bazarında kadrlar jetispewshiligin saplastırıwǵa járdem beredi" |
| 9 | B — Jalpı ishki óniminiń (JÍÓ) | 8 | "mámleket Jalpı ishki óniminiń (JÍÓ) ósiwine úlken úles qosadı" |
| 10 | C — Ǵárezsiz, básekige shıdamlı hám ruwxıy rawajlanǵan | 9 | "keleshekte ǵárezsiz, básekige shıdamlı hám ruwxıy rawajlanǵan tulǵa bolıp jetilisiwin támiyinleytuǵın" |

Noto'g'ri variantlar ataylab taqdimot mazmuniga aniq zid qilib tuzilgan (masalan, "Tek ǵana sport jarısları", "Jumıs orınların azaytıwǵa") va tashqi faktga tayanmaydi. 1-savoldagi noto'g'ri variantlar ham S-T-E-M harflari bilan boshlanadi, lekin taqdimotdagi ochilishga mos emas.
