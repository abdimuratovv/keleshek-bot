# "Keleshek qızları" Telegram boti — dizayn hujjati (v1)

**Sana:** 2026-12-03
**Holat:** birinchi versiya (demo) uchun dizayn
**Asos:** buyurtmachining taqdimoti — "Tálimde hám keleshek kásiplerinde qızlardıń ózligin rawajlandırıw" (muallif: psixolog Nurgalieva Zulfiya, qoraqalpoq tilida, 10 slayd)

---

## 1. Maqsad va nima uchun

Buyurtmachi (psixolog) o'z taqdimoti mavzusida Telegram bot buyurtma qildi. Buyurtmachidan kelgan ma'lumot juda kam:
- foydalanuvchi botga kirib **ism-familiyasini kiritadi**;
- botda **testlar** va **psixologik o'yinlar** bo'ladi.

Shu sababli ish **iterativ** olib boriladi: biz taqdimot mazmuni asosida **birinchi versiyani** quramiz, buyurtmachiga ko'rsatamiz, u nimani qoldirish, o'zgartirish, qo'shish yoki olib tashlash kerakligini aytadi, keyin ikkinchi, yaxshilangan versiyani qilamiz.

Demak, v1 ning asl vazifasi — **buyurtmachiga "mana shunday bo'lishi mumkin" deb ko'rsatish va aniq fikr olish**. Shuning uchun:
- bot to'liq ishlaydigan va ko'rinishi ta'sirli bo'lishi kerak;
- lekin keyingi o'zgarishlar arzon bo'lishi kerak — **barcha matnlar va savollar koddan alohida** saqlanadi.

## 2. Auditoriya va til

- **Foydalanuvchilar:** maktab o'quvchisi qizlar, taxminan **14–17 yosh** (buyurtmachi hali aytmagan; v1 uchun shunday qabul qilindi, keyin yosh toifasi o'zgarsa kontent moslashtiriladi).
- **Admin:** psixolog (buyurtmachi) **va** dasturchi. Buyurtmachi v1 ni o'zi telefonida bir necha kun sinab ko'radi (balki bir-ikki o'quvchiga ham beradi) va `/natijalar` ni o'zi sinaydi.
- **Til:** bot interfeysi va barcha kontent — **qoraqalpoq tili, lotin yozuvi** (taqdimot tili bilan bir xil, taqdimotdagi imlo uslubi: á, ó, ú, ı, ǵ, ń). Boshqa tillar v1 da yo'q, lekin barcha matnlar bitta joyda bo'lgani uchun keyin qo'shish oson.

## 3. Maqsadlar, maqsad emaslar, anti-maqsadlar

**Maqsadlar (v1):**
1. Ism-familiya bilan ro'yxatdan o'tish.
2. 4 ta interaktiv modul: kasbiy yo'nalish testi, o'ziga ishonch so'rovnomasi, viktorina, psixologik hikoya-o'yin.
3. Foydalanuvchi har bir modul oxirida darhol shaxsiy natija va izoh oladi.
4. Admin `/natijalar` buyrug'i bilan barcha natijalarni ko'radi va Excel fayl oladi.
5. Matn/savollarni kodga tegmasdan o'zgartirish mumkin.
6. Bot **Render (bepul reja)** da doimiy ishlaydi, ma'lumotlar **Supabase (bepul Postgres)** da saqlanadi — buyurtmachi istalgan paytda sinab ko'ra olishi uchun.

**Maqsad emas (v1 da qilinmaydi):**
- pullik hosting, monitoring, avtomatik zaxira nusxa (backup);
- ko'p tillilik;
- foydalanuvchilarga ommaviy xabar (rassylka), admin panel orqali kontent tahrirlash, veb-panel;
- turli yosh toifalari uchun alohida kontent;
- to'lovlar, reyting jadvallari, sertifikatlar.

**Anti-maqsadlar (texnik ishlasa ham muvaffaqiyatsizlik hisoblanadi):**
- Psixologik so'rovnoma natijasi **tashxis kabi** ko'rinishi (masalan, "sizda past o'zbaho bor" kabi tamg'a). Natijalar doim qo'llab-quvvatlovchi, rivojlanishga undovchi ohangda bo'lishi va "bu tashxis emas" degan izoh bo'lishi kerak.
- Voyaga yetmagan qizlardan **shaxsiy yoki nozik ma'lumot** so'rash (oilaviy holat, erta turmush haqida shaxsiy savollar, telefon raqami va h.k.). Taqdimotdagi erta turmush mavzusi faqat umumiy bilim/viktorina darajasida, shaxsiy savol sifatida emas.
- Kontentni o'zgartirish uchun Python kodini tahrirlash kerak bo'lishi.
- Bot "qotib qolishi" — foydalanuvchi har doim bosh menyuga qaytishi mumkin bo'lishi kerak.

## 4. Cheklovlar

- **Render bepul rejasi** (manba: render.com/docs/free):
  - bepul faqat **web service** turi mavjud (background worker bepul emas) → bot HTTP portni tinglaydigan web servis bo'lishi shart;
  - 15 daqiqa kiruvchi HTTP so'rov bo'lmasa servis uxlaydi, uyg'onishi ~1 daqiqa;
  - workspace'ga oyiga **750 bepul soat**; 31 kunlik oy = 744 soat → **bitta** doim uyg'oq servis sig'adi. Shu workspace'da boshqa doim uyg'oq bepul servis bo'lmasligi kerak (aks holda limit tugab, oy oxirigacha barcha bepul servislar to'xtatiladi) — kerak bo'lsa bot uchun alohida workspace;
  - **fayl tizimi vaqtinchalik**: restart, redeploy yoki uxlashda lokal fayllar o'chadi, bepul rejada doimiy disk yo'q → **SQLite production'da ishlatilmaydi**.
- Uyg'oq tutish: dasturchi tashqi cron xizmatini (cron-job.org) har 10 daqiqada botning `/health` manziliga so'rov yuboradigan qilib sozlaydi (kod tashqarisida, README'da yoziladi).
- **Supabase bepul rejasi**: 7 kun davomida faollik past bo'lsa loyiha pauzaga tushadi (kuniga bir necha so'rov yetarli; pauzadan bir yil ichida ma'lumotlari bilan tiklanadi).
- Bot tokeni, admin ID'lari va baza manzili kodda emas — muhit o'zgaruvchilarida (lokal: `.env`, Render: Environment).
- Bitta jarayon. Kutilayotgan yuklama: o'nlab–yuzlab foydalanuvchi.
- Kontent qoraqalpoq tilida AI tomonidan yoziladi → **til sifati kafolatlanmagan**; demo paytida buyurtmachiga matnlarni tekshirib berish so'raladi (bu v1 ning ochiq xavfi, 12-bo'limga qarang).

## 5. Yondashuvlar

| Yondashuv | Tavsif | Afzallik | Kamchilik |
|---|---|---|---|
| **A. Python + aiogram 3** ✅ tanlandi | aiogram 3 (FSM bilan), SQL baza, openpyxl, kontent JSON fayllarda | Telegram bot va Excel uchun eng ko'p tayyor yechim/misol; tez yoziladi; kontent alohida | FSM tushunchasini o'zlashtirish kerak |
| B. Node.js + grammY + SQLite | A bilan deyarli bir xil imkoniyat | Kelajakdagi Node backend kursi uchun mashq | Bot+Excel uchun Python ekotizimi boyroq; ustunligi yo'q |
| C. No-code konstruktor | Tayyor bot-konstruktor xizmati | Eng tez | Excel eksport, yo'nalish bo'yicha ball hisoblash, hikoya-o'yin cheklangan yoki pullik; v2 da o'zgartirish qiyin — chiqarib tashlandi |

**Tanlov:** A — foydalanuvchi tanladi. Sabab: eng tez yoziladi, kontent alohida bo'lgani uchun v2 ga o'tish arzon.

### 5.1. Joylashtirish va baza

Buyurtmachi v1 ni o'zi bir necha kun sinab ko'rgani uchun bot doim onlayn bo'lishi kerak. Hosting — **Render bepul web service** (foydalanuvchi qarori). Render bepul rejasida fayl tizimi vaqtinchalik bo'lgani uchun baza tashqarida bo'lishi shart:

| Baza | Afzallik | Kamchilik |
|---|---|---|
| **Supabase bepul Postgres** ✅ tanlandi | Muddati tugamaydi; faqat 7 kun faolsizlikda pauza, bir yil ichida ma'lumot bilan tiklanadi | Alohida xizmat (Render'dan tashqari) |
| Render bepul Postgres | Hammasi bitta panelda | Yaratilgandan 30 kun o'tib yopiladi, yana 14 kundan keyin ma'lumot bilan o'chiriladi — v2 davriga to'g'ri kelishi mumkin |
| SQLite Render'da | Eng oddiy | Har restart/redeploy/uxlashda barcha natijalar o'chadi — chiqarib tashlandi |

**Bot rejimi:** Render'da **webhook** (aiohttp server). Polling + alohida `/health` server ham mumkin edi, lekin unda ping o'tmay qolsa bot uxlab qoladi va uni hech narsa uyg'otmaydi. Webhook'da esa Telegram'ning so'rovi o'zi servisni uyg'otadi (birinchi javob ~1 daqiqa kechikadi, Telegram so'rovni qayta yuboradi — xabar yo'qolmaydi). Lokal ishlab chiqishda — **polling** (ommaviy URL kerak emas). *(Dizayner qarori.)*

## 6. Foydalanuvchi oqimi

### 6.1. Ro'yxatdan o'tish
```
/start
 └─ (yangi foydalanuvchi)
     Bot: Qutlıqlaw xabari + bot nima haqida (2–3 gap, taqdimot mavzusi asosida)
     Bot: "Atıńızdı jazıń:"          → foydalanuvchi: Aysulu
     Bot: "Familiyańızdı jazıń:"     → foydalanuvchi: Bekmuratova
     Bot: "Raxmet, Aysulu! ..." + Bas menyu
 └─ (ro'yxatdan o'tgan foydalanuvchi)
     Bot: "Qaytıp kelgenińiz menen, Aysulu!" + Bas menyu
```
- Ism va familiya **alohida** so'raladi (Excel'da alohida ustunlar bo'lishi uchun).
- Tekshiruv: 2–40 belgi, faqat harflar (lotin, kirill va qoraqalpoq harflari — har qanday Unicode harf), bo'sh joy, defis va apostrof; raqam yoki faqat belgi bo'lsa — muloyim qayta so'rash. Bosh harf avtomatik katta qilinadi.
- Ro'yxatdan o'tmagan foydalanuvchi har qanday boshqa xabar yuborsa — ro'yxatdan o'tishga yo'naltiriladi.
- Ism-familiya bir marta so'raladi va saqlanadi. Ismni o'zgartirish v1 da yo'q (kerak bo'lsa admin bazada tuzatadi; v2 uchun nomzod).

### 6.2. Bosh menyu (inline tugmalar)
```
🏠 Bas menyu
├─ 🧭 Saǵan qaysı jónelis say?        (kasbiy yo'nalish testi)
├─ 💪 Ózińe isenim                     (o'ziga ishonch so'rovnomasi)
├─ 🧠 Viktorina                        (bilim testi)
├─ 🎮 Keleshektegi bir kún             (psixologik hikoya-o'yin)
├─ 📊 Meniń nátiyjelerim
└─ ℹ️ Bot haqqında
```
(Tugma matnlari — taxminiy; aniq matnlar `texts.json` da.)

### 6.3. Umumiy xatti-harakat (barcha modullar uchun)
- Savollar **inline tugmalar** bilan beriladi; har bir savolda progress: `3/12`.
- Telegram inline tugmalarida uzun matn kesilib qoladi. Shuning uchun yo'nalish testi, viktorina va hikoya-o'yinda **variantlar xabar matnida** `A) … B) … C) … D)` ko'rinishida yoziladi, tugmalar esa faqat `A` `B` `C` `D` harflari (bir qatorda). O'ziga ishonch so'rovnomasida shkala qisqa bo'lgani uchun tugmalarda to'liq matn (har biri alohida qatorda).
- Javob tanlangach, oldingi xabar tahrirlanadi (yangi xabar yuborilmaydi) — chat toza turadi.
- Har bir savol ostida `🏠 Bas menyu` tugmasi bor — bosilsa modul bekor qilinadi, **tugallanmagan urinish saqlanmaydi**.
- `/start` yoki `/menu` istalgan paytda modulni bekor qiladi va bosh menyuni ko'rsatadi.
- Eski xabardagi tugma bosilsa (eskirgan holat) — "Bul soraw eskirdi" deb, bosh menyu ko'rsatiladi.
- Modulni **qayta topshirish mumkin**, har bir urinish bazada alohida saqlanadi.
- Natija xabari oxirida: `🔁 Qaytadan` va `🏠 Bas menyu` tugmalari.

## 7. Modullar

### 7.1. 🧭 "Saǵan qaysı jónelis say?" — kasbiy yo'nalish testi
Taqdimotdagi 6 yo'nalishga asoslangan:

| Kalit | Yo'nalish |
|---|---|
| `languages` | Shet tillerin úyreniw |
| `mobilography` | Mobilografiya |
| `confectionery` | Kondıter tarawı |
| `advertising` | Reklama jónelisi |
| `ai` | Jasalma intellekt |
| `business` | Jeke biznes |

- **12 ta vaziyatli savol**, har birida **4 ta variant**. Har bir variant aynan bitta yo'nalishga +1 ball beradi.
- Muvozanat: 12 × 4 = 48 variant → har bir yo'nalish **aniq 8 marta** uchraydi (kontent validatsiyasi buni tekshiradi).
- Savollar o'smir hayotidan: "Bos waqtıńda nemese kóbirek únaydı?", "Mektepte joybar tapsırıldı, sen qaysı bólimin alasań?" va h.k. Variantlar tartibi har savolda aralash (yo'nalishlar doim bir xil o'rinda turmasligi uchun — bu kontentda qo'lda qilinadi, runtime'da emas).
- **Natija:** eng ko'p ball olgan yo'nalish. Teng bo'lsa — eng ko'p ballga ega **barcha** yo'nalishlar ko'rsatiladi (maks. 3 ta; 3 tadan ko'p teng bo'lsa — "senin qızıǵıwshılıqlarıń keń" degan maxsus natija + top-3).
- Har bir yo'nalish uchun natija kartochkasi: tavsif (3–4 gap), bu yo'nalishga mos kuchli tomonlar, **3 ta "birinchi qadam"** maslahati (masalan, bepul onlayn kurs turi, mashq g'oyasi), taqdimotdagi g'oyaga bog'lovchi ilhomlantiruvchi gap.
- Qo'shimcha: barcha 6 yo'nalish bo'yicha ballar qisqa diagramma ko'rinishida (matnli shkala, masalan `🟪🟪🟪🟪⬜⬜ 4`).

### 7.2. 💪 "Ózińe isenim" — o'ziga ishonch so'rovnomasi
- **10 ta tasdiq**, javob shkalasi 4 ballik: `Tolıq kelisemen / Kelisemen / Kelispeymen / Pútkilley kelispeymen`.
- Tasdiqlar o'smir qizlar uchun **original yoziladi** (mavjud klinik shkalalardan nusxa olinmaydi); mavzular: o'z qobiliyatiga ishonch, xatoga munosabat, fikrini aytish, maqsad qo'yish, yangi narsani sinash.
- 10 ta tasdiqdan ~4 tasi **teskari** (salbiy ifodalangan) — ball teskari hisoblanadi. Qaysi biri teskari ekanligi kontent faylida belgilanadi.
- Har bir javob 1–4 ball → jami 10–40.
- **3 ta daraja** (chegaralar kontent faylida):
  - 10–22: "Isenimińdi bekkemlew waqtı" — iliq, qo'llab-quvvatlovchi ohang + 3 amaliy mashq;
  - 23–31: "Jaqsı tiykar" — kuchli tomonlarni ta'kidlash + 3 maslahat;
  - 32–40: "Joqarı isenim" — liderlik/boshqalarni qo'llab-quvvatlash g'oyalari + 3 maslahat.
- Har bir natija oxirida majburiy izoh: *"Bul test diagnoz emes, tek ózińdi jaqsıraq túsiniwge járdem beredi. Soraw bolsa, mektep psixologına múrájat et."*
- Bosh menyudan modulga kirishda ham qisqa izoh: "Durıs yamasa nadurıs juwap joq".

### 7.3. 🧠 Viktorina — bilim testi
- **10 ta savol**, har birida 4 variant, bittasi to'g'ri.
- Mavzular faqat taqdimotdan (to'liq matni — Ilova A): STEM nima, qizlar uchun grantlar/stipendiyalar/onlayn kurslar, 6 yo'nalish, ijtimoiy-iqtisodiy ta'sir (kadrlar yetishmovchiligi, YaIM — JÍÓ), ta'lim va liderlik, zamonaviy imkoniyatlar.
- **Muhim:** taqdimotda aniq grant nomlari, raqamlar yoki statistika yo'q. Viktorina savollari faqat taqdimotdagi tushunchalar darajasida tuziladi; **taqdimotda yo'q fakt, raqam, grant yoki tashkilot nomi o'ylab topilmaydi** (bu matnni psixolog tekshiradi va u muallif sifatida ko'rsatiladi). Umumiy bilim savoli (masalan, STEM qisqartmasining ochilishi) taqdimotda bor bo'lsagina ishlatiladi.
- Javob berilgach darhol: ✅/❌ + to'g'ri javob + **1 gaplik izoh**, keyin `Keyingi ➡️` tugmasi.
- **Natija:** `7/10` + 3 darajali izoh (0–4, 5–7, 8–10; chegaralar kontentda).

### 7.4. 🎮 "Keleshektegi bir kún" — psixologik hikoya-o'yin
- Foydalanuvchi o'zini 10 yildan keyingi qiz sifatida tasavvur qiladi va kun davomida **6 ta vaziyatda** tanlov qiladi (ertalab, o'qish/ish, muammo, jamoa, kutilmagan imkoniyat, kechki xulosa).
- Har bir vaziyatda **3 ta variant**. Hikoya **chiziqli** (tarmoqlanmaydi): tanlov keyingi vaziyatni o'zgartirmaydi, lekin har bir tanlovdan keyin 1 gaplik "hikoya davomi" javobi chiqadi (tanlovga mos).
- Har bir variant **bitta xislat**ga +1 ball beradi. 6 × 3 = 18 variant 4 xislatga teng bo'linmaydi: har bir xislat **4 yoki 5 marta** uchraydi, bitta vaziyatda bir xislat ikki marta takrorlanmaydi (kontent validatsiyasi tekshiradi). *(Dizayner qarori.)* 4 ta xislat:

| Kalit | Xislat (taxminiy nom) |
|---|---|
| `leader` | Basshı / lider |
| `creator` | Dóretiwshi |
| `researcher` | Izertlewshi |
| `helper` | Járdemshi / jámáát adamı |

- **Natija:** eng kuchli xislat profili — "Seniń kúshli tárepiń: …" + tavsif + bu xislat 6 yo'nalishdan qaysilariga ayniqsa mos kelishi + 2 maslahat. Teng bo'lsa — kontentda belgilangan tartib bo'yicha birinchisi asosiy, ikkinchisi "qosımsha kúshli tárep" sifatida ko'rsatiladi.

### 7.5. 📊 Meniń nátiyjelerim
- Har bir modul bo'yicha **oxirgi** natija: natija nomi, ball (bo'lsa), sana. Topshirilmagan modul uchun — "Ele tapsırılmaǵan" + o'sha modulga tugma.

### 7.6. ℹ️ Bot haqqında
- Taqdimot mavzusi va maqsadi haqida 3–5 gap (slayd 1, 2, 10 asosida), muallif: psixolog Nurgalieva Zulfiya (kontentda; buyurtmachi xohlamasa olib tashlanadi).

## 8. Admin funksiyalari

- Admin — `ADMIN_IDS` muhit o'zgaruvchisidagi vergul bilan ajratilgan Telegram ID'lar: v1 da **dasturchi va buyurtmachi** ID'lari. Admin bo'lmagan foydalanuvchi uchun admin buyruqlari mavjud emasdek ishlaydi (javob bermaydi yoki oddiy menyu).
- `/natijalar`:
  1. Qisqa matnli hisobot: jami foydalanuvchilar, har bir modul bo'yicha tugallangan urinishlar soni, yo'nalish testida har bir yo'nalish necha marta natija bo'lgani, viktorina o'rtacha balli, o'ziga ishonch darajalari taqsimoti.
  2. **Excel fayl** (`natijalar_YYYY-MM-DD.xlsx`):
     - `Paydalanıwshılar` varag'i: Atı, Familiyası, Telegram username, Dizimnen ótken sána, tugallangan modullar soni;
     - har bir modul uchun alohida varaq: Atı, Familiyası, Sána-waqıt, Nátiyje (nomi), Ball, (yo'nalish testida — 6 yo'nalish bo'yicha ballar alohida ustunlarda; o'ziga ishonchda — jami ball va daraja; viktorinada — to'g'ri javoblar soni; o'yinda — 4 xislat ballari);
     - **barcha urinishlar** (faqat oxirgisi emas), sana bo'yicha tartiblangan;
     - sarlavha qatori qalin, ustun kengliklari moslashtirilgan, sarlavha qatori qotirilgan (freeze).
- Ma'lumot bo'lmasa — "Ele nátiyje joq" xabari, fayl yuborilmaydi.
- Vaqt zonasi: Excel va xabarlardagi sanalar **Asia/Tashkent** vaqtida.

## 9. Ma'lumotlar

### 9.1. Baza
- **Production:** Supabase Postgres. **Lokal ishlab chiqish va testlar:** SQLite. Bitta kod, farq faqat `DATABASE_URL` da (SQLAlchemy 2.0 async: `postgresql+asyncpg://…` yoki `sqlite+aiosqlite:///…`).
- Jadvallar v1 da bot ishga tushganda yaratiladi (`create_all`, agar mavjud bo'lmasa). Migratsiya vositasi (Alembic) v1 da yo'q. *(Dizayner qarori.)*

```
users
  tg_id         BIGINT PRIMARY KEY  -- Telegram ID 32-bitdan katta bo'lishi mumkin → BIGINT shart
  first_name    TEXT NOT NULL       -- foydalanuvchi kiritgan ism
  last_name     TEXT NOT NULL       -- foydalanuvchi kiritgan familiya
  username      TEXT                -- Telegram @username (bo'lmasligi mumkin)
  created_at    TIMESTAMPTZ NOT NULL

attempts
  id            BIGINT/SERIAL PRIMARY KEY (avtomatik)
  tg_id         BIGINT NOT NULL REFERENCES users(tg_id)
  module        TEXT NOT NULL       -- 'career' | 'confidence' | 'quiz' | 'story'
  result_key    TEXT NOT NULL       -- masalan 'ai', 'level_2', 'leader', 'quiz_high'
  score         INTEGER             -- jami ball (bo'lsa)
  details       JSON NOT NULL       -- yo'nalish/xislat bo'yicha ballar va berilgan javoblar
  finished_at   TIMESTAMPTZ NOT NULL
```
- Faqat **tugallangan** urinishlar yoziladi.
- Jarayondagi holat (qaysi savolda, yig'ilgan ballar) aiogram FSM'da (**xotirada**) saqlanadi. Render servisi qayta ishga tushsa yoki redeploy bo'lsa, tugallanmagan test yo'qoladi — foydalanuvchi eski tugmani bossa "Bul soraw eskirdi" + bosh menyu (6.3). v1 uchun qabul qilinadi.

### 9.2. Kontent fayllari (`content/`)
Barcha foydalanuvchiga ko'rinadigan matn koddan tashqarida:
- `texts.json` — interfeys matnlari (salomlashish, tugmalar, xato xabarlari, izohlar);
- `career.json`, `confidence.json`, `quiz.json`, `story.json` — har bir modulning savollari, variantlari, ball qoidalari, natija matnlari va daraja chegaralari.

Talablar:
- Har bir fayl uchun aniq sxema; bot ishga tushganda **kontent validatsiyasi** o'tadi (masalan: yo'nalish testida har yo'nalish 8 marta; viktorinada har savolda aynan 1 to'g'ri javob; daraja chegaralari bo'shliqsiz va kesishmasdan butun diapazonni qoplaydi; har bir natija kalitining matni bor; xabar matni Telegram'ning 4096 belgilik chegarasidan oshmaydi). Xato bo'lsa — bot ishga tushmaydi va aniq xato xabari chiqaradi.
- Kontentni o'zgartirish → faqat JSON tahrirlash + botni qayta ishga tushirish.
- Kontentga qo'shimcha: `content/README.md` — sxema va qanday tahrirlash qisqa izohi (v2 da tahrirlashni osonlashtirish uchun).

## 10. Texnik qarorlar

- **Python 3.11+**, **aiogram 3.x**, **SQLAlchemy 2.0 (async)** + **asyncpg** (Postgres) + **aiosqlite** (lokal/testlar), **openpyxl**, **python-dotenv**, aiohttp (aiogram bilan keladi).
- Bitta jarayon, ikki rejim (`BOT_MODE` muhit o'zgaruvchisi):
  - `polling` — lokal ishlab chiqish;
  - `webhook` — Render: aiohttp server `PORT` (Render beradi) da tinglaydi; Telegram yangilanishlari maxfiy yo'lga keladi; `secret_token` tekshiriladi; ishga tushganda webhook avtomatik o'rnatiladi (manzil `RENDER_EXTERNAL_URL` — Render o'zi beradi — yoki `BASE_URL` dan).
  - `GET /health` — `200 OK` qaytaradi (cron-job.org ping va Render health check uchun). Bazaga murojaat qilmaydi (ping Supabase'ni ortiqcha yuklamasligi uchun).
- Muhit o'zgaruvchilari: `BOT_TOKEN`, `ADMIN_IDS`, `DATABASE_URL`, `BOT_MODE`, `WEBHOOK_SECRET`, (ixtiyoriy) `BASE_URL`. Lokal: `.env` (`.env.example` repoda, `.env` — `.gitignore` da); Render: servis Environment sozlamalari.
- **Supabase ulanishi:** Render'dan Supabase'ga **Session pooler** ulanish manzili ishlatiladi (IPv4 bilan ishlaydi; to'g'ridan-to'g'ri ulanish IPv6 talab qilishi mumkin). Transaction pooler (6543-port) ishlatilmaydi — asyncpg'ning prepared statement'lari bilan muammo beradi. Ulanishlar havzasi kichik (masalan, 5) va `pool_pre_ping` yoqilgan (Supabase uzoq turgan ulanishlarni uzishi mumkin).
- **Render deploy:** GitHub repo'dan web service; build: `pip install -r requirements.txt`; start buyrug'i README'da. `render.yaml` (Blueprint) qo'shilishi mumkin — quruvchi ixtiyorida. Uyg'oq tutish uchun cron-job.org sozlamasi (har 10 daqiqada `GET https://<servis>.onrender.com/health`) README'da qadam-baqadam yoziladi.
- Ball hisoblash va natija aniqlash — Telegram'dan mustaqil **sof funksiyalar** (alohida modul), shunda ular testlanadi.
- **Testlar (pytest):** ball hisoblash va natija aniqlash (teng holatlar, chegaralar, teskari savollar), kontent validatsiyasi (haqiqiy kontent fayllari validatsiyadan o'tadi + buzilgan namunalar rad etiladi), baza qatlami (vaqtinchalik SQLite, BIGINT'ga sig'adigan katta Telegram ID bilan), Excel generatsiyasi (varaqlar, ustunlar, qatorlar soni), `/health` javobi. Telegram handlerlari uchun to'liq integratsion test shart emas.
- `README.md`: BotFather'dan token olish, `.env` to'ldirish, o'z va buyurtmachining Telegram ID'sini bilish usuli, lokal ishga tushirish, Supabase loyihasini yaratish va Session pooler manzilini olish, Render'ga deploy, cron-job.org sozlash, kontentni tahrirlash.

## 11. Quruvchiga qoldirilganlar

- Papka/fayl tuzilmasi, routerlar bo'linishi, FSM holatlari nomlari.
- callback_data formati (aiogram CallbackData fabrikasi tavsiya etiladi).
- JSON sxemalarining aniq ko'rinishi (9.2 talablari doirasida).
- Logging darajasi va formati.
- Barcha kontent matnlarini qoraqalpoq tilida yozish (7-bo'lim talablari, taqdimot uslubi va imlosi bo'yicha).

## 12. Ochiq xavflar va demo uchun eslatmalar

- **Til sifati:** qoraqalpoqcha matnlar AI tomonidan yoziladi. Demo paytida buyurtmachidan (u qoraqalpoq tilida yozadi) matnlarni tekshirib berish so'raladi.
- **Auditoriya:** 14–17 yosh qabul qilingan — buyurtmachi tasdiqlashi kerak.
- **Psixologik kontent:** o'ziga ishonch so'rovnomasi va hikoya-o'yin mutaxassis tomonidan tekshirilmagan; buyurtmachi psixolog sifatida ko'rib chiqishi kerak.
- **Shaxsiy ma'lumot:** faqat ism, familiya va Telegram username saqlanadi; ular faqat admin'ga ko'rinadi.
- **Render soat limiti:** 750 soat/oy faqat bitta doim uyg'oq bepul servisga yetadi. Shu workspace'dagi boshqa bepul servislar uyg'oq tutilmasligi kerak (yoki bot alohida workspace'da).
- **Sovuq start:** cron ping ishlamay qolsa, bot uxlaydi; birinchi foydalanuvchi javobni ~1 daqiqa kutadi.
- **Redeploy:** har bir deploy paytida o'sha lahzada test topshirayotgan foydalanuvchining tugallanmagan testi yo'qoladi (saqlangan natijalar Supabase'da qoladi).
- **Supabase pauzasi:** bir hafta hech kim foydalanmasa loyiha pauzaga tushadi — dashboard'dan "Resume" bilan tiklanadi.

## 13. v2 uchun nomzodlar (buyurtmachi fikriga qarab)

- Pullik hosting / monitoring / zaxira nusxa (agar bot doimiy ishlatilsa).
- Sinf / maktab maydonlari (psixolog uchun guruhlash).
- Boshqa yosh toifalari yoki tillar (o'zbek, rus).
- Ismni o'zgartirish, ommaviy xabar yuborish, admin orqali kontent tahrirlash.
- Qo'shimcha o'yinlar/testlar.

## Ilova A. Taqdimotning to'liq matni (kontent manbai)

Quyidagi matn buyurtmachi taqdimotidan aynan ko'chirildi. Kontent shu matn asosida, shu imlo va uslubda yoziladi.

### Slayd 1

> Tálimde hám keleshek kásiplerinde qızlardıń ózligin rawajlandırıw

> Psixolog

> Men Nurgalieva Zulfiya  1-sanlı ulıwma túrdegi mámleketlik  mektepke shekemgi bilimlendiriw  shólkemi psixologı bolaman. Meniń tańlaǵan temamnıń maqseti házirgi waqıtta hayal-qızlarımız ushın qaratılǵan itibar hámde keńnen jaratılǵan imkaniyatlar mazmunı hám onnan paydalanıw.

### Slayd 2

> "Keleshek qızları hám zamanagóy imkaniyatlar" teması házirgi waqıtta júdá áhmiyetli bolıp, ol jas qızlardıń bilim alıwı, qánigelik iyelewi, innovaciyalıq texnologiyalar hám liderlik qábiletlerin rawajlandırıwdaǵı rolin óz ishine aladı.

> Keleshek qızları hám zamanagóy  imkaniyatlar

### Slayd 3

> Zamanagóy imkaniyatlar hám bilim alıw
> Búgingi kúnge kelip, qızlar ushın IT tarawı, STEM pánleri (ilim, texnologiya, injeneriya hám matematika), hám shet tillerin úreniw boyınsha keń kólemli stipendiyalar, onlayn kurslar hám grantlar jaratılmaqta.

> Zamanagóy imkaniyatlar hám bilim alıw

### Slayd 4

> Keleshek qızları tek ǵana óz bilim alıwı menen sheklenbey, al startap joybarları, biznes hám mámleketlik basqarıw orınlarında da ózleriniń basshılıq qábiletlerin kórsetip atır. Zamanagóy mámleket siyasatı da hayal-qızlardıń jámiyettegi ornın kútewge úlken itibar qaratadı.

> Sociallıq-ekonomikalıq belsendilik

### Slayd 5

> Ózimizge belgili bolǵanday hayal-qızlarımızdı erte turmıs qurıw boyınsha ázelden qalıp ketken túsiniklerde joq emes.  Tilekke qarsı házirde qızlarımızdı sonıń arasında jas ana qızlardı da qollap jáne joqarı maǵlıwmatqa iye bolıp bilimlerin jánede arttırıp barıw.

> Bul tiykarǵı 6 jónelis hár bir qızlardıń ózin rawajlandırıw hámde usı tarawlarda óz sheberligin kórsetip xalqımızǵada da zamanagóy túsinikti engizdiriw.

> Shet tillerin úyreniw

> Mobilografiya

> Kondıter tarawıı

> Reklama jónelisi

> Jasalma ıntellekt

> Jeke biznes hám qızlardı qollap quwatlaw

> Hayal- qızlardıń belsendiligi

### Slayd 6

> Tálim hám keleshek kásipte hayal-qızlardı qollap-quwatlaw olardıń STEM tarawlarındaǵı belsendiligin arttırıw, arnawlı grantlar ajıratıw, mentorlıq sistemasın jolǵa qoyıw hám zamanagóy kás-ónerlerge oqıtıw arqalı ámelge asırıladı.

> STEM tarawı

### Slayd 7

> Másele mánisin anıqlaw

> Bilimlendiriw hám keleshek kásiplerinde hayal-qızlardı qollap-quwatlaw XXI ásirde sociallıq-ekonomikalıq rawajlanıwdıń tiykarǵı faktorlarınıń biri bolıp tabıladı. Ásirese, STEM (Science, Technology, Engineering, and Mathematics) tarawlarında gender teńligine erisiw jámiyettiń intellektual potencialın arttıradı.

### Slayd 8

> Sociallıq hám ekonomıkalıq tásir

> Hayal-qızlardıń keleshek kásiplerinde belsendiligin arttırıwshańlıq kásip miynet bazarında kadrlar jetispewshiligin saplastırıwǵa járdem beredi. Sonday-aq, shańaraq abadanlıǵın támiyinlep, mámleket Jalpı ishki óniminiń (JÍÓ) ósiwine úlken úles qosadı.

### Slayd 9

> Búginniń aktual máselesi

> IT dástúri menen rawajlanıw

> Bul tema qızlardıń zamanagóy bilimlerdi iyelew arqalı keleshekte ǵárezsiz, básekige shıdamlı hám ruwxıy rawajlanǵan tulǵa bolıp jetilisiwin támiyinleytuǵın tiykarǵı faktorlardı ashıp beredi.

### Slayd 10

> Juwmaqlawshı bahalaw
> Bilimlendiriw hám keleshek kásiplerinde hayal-qızlardı qollap-quwatlaw – bul tek ǵana ádalatlılıq prinspi emes, bálki turaqlı rawajlanıwdıń hám innovaciyalıq ósiwdiń kepili bolıp tabıladı.

