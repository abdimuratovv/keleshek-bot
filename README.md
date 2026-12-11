# Keleshek bot

Qoraqalpoq tilidagi Telegram bot (aiogram 3): ism-familiya bilan ro'yxatdan o'tish, 4 ta modul (yo'nalish testi, o'ziga ishonch, viktorina, hikoya-o'yin), shaxsiy natijalar va admin uchun `/natijalar` + Excel.

## 1. Lokal ishga tushirish

1. **Bot tokeni:** Telegram'da @BotFather ga `/newbot` yuboring va berilgan tokenni oling.
2. **`.env` fayli:** `.env.example` ni `.env` nomi bilan nusxalang va to'ldiring:
   - `BOT_TOKEN` - BotFather bergan token;
   - `ADMIN_IDS` - admin Telegram ID'lari, vergul bilan (o'zingizniki va buyurtmachiniki);
   - `BOT_MODE=polling`; `DATABASE_URL` ni o'zgartirmasangiz, lokal SQLite (`data/bot.db`) ishlatiladi.
3. **O'z Telegram ID'ngizni bilish:** Telegram'da @userinfobot ga `/start` yuboring - u ID'ni ko'rsatadi. Buyurtmachi ham shunday qiladi.
4. **O'rnatish va ishga tushirish** (Python 3.11+):

   ```
   python -m venv .venv
   .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   python -m bot
   ```

5. **Testlar:**

   ```
   pip install -r requirements-dev.txt
   python -m pytest
   ```

## 2. Supabase (baza)

1. Supabase'da yangi loyiha yarating (parolni eslab qoling).
2. Loyiha sahifasida **Connect** tugmasini bosing va **Session pooler** ulanish manzili (URI) ni oling.
3. Uni `DATABASE_URL` ga qo'ying, `[YOUR-PASSWORD]` o'rniga loyiha parolini yozing.
   - `postgresql://` prefiksi dastur tomonidan avtomatik `postgresql+asyncpg://` ga o'giriladi, qo'lda o'zgartirish shart emas.
   - **Transaction pooler (6543-port) ishlatilmasin** - asyncpg bilan muammo beradi. To'g'ridan-to'g'ri ulanish ham tavsiya etilmaydi (IPv6 talab qilishi mumkin).
   - Parolda `@ / # : ? %` kabi belgilar bo'lsa, ular URL-kodlangan bo'lishi kerak (masalan `@` -> `%40`, `/` -> `%2F`, `#` -> `%23`, `:` -> `%3A`), aks holda manzil noto'g'ri o'qiladi. Kodlash: `python -c "import urllib.parse; print(urllib.parse.quote('PAROL', safe=''))"`.
4. Jadvallar bot birinchi marta ishga tushganda o'zi yaratiladi.
5. **Shaxsiy ma'lumot himoyasi (RLS):** Supabase `public` sxemadagi jadvallarni Data API (PostgREST) orqali `anon` kaliti bilan ochib beradi. Shuning uchun bot ishga tushganda `users` va `attempts` jadvallarida **Row Level Security** ni yoqadi (`ALTER TABLE ... ENABLE ROW LEVEL SECURITY`, har safar xavfsiz qayta bajariladi). Policy yo'q - demak `anon`/`authenticated` rollari hech narsa ko'rmaydi; bot jadval egasi sifatida ulanadi va RLS uni cheklamaydi.
   - Birinchi deploy'dan keyin Supabase dashboard'da **Advisors -> Security Advisor** ni oching va `users`, `attempts` uchun "RLS disabled" ogohlantirishi yo'qligini tekshiring.

## 3. Render (deploy)

1. Kerak bo'lsa, bot uchun alohida yangi (Hobby) workspace yarating (qarang: 5-bo'lim).
2. **New -> Web Service** -> GitHub repo'ni ulang.
3. Sozlamalar:
   - Runtime: **Python**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python -m bot`
   - **Instance Type: Free**
   - **Health Check Path:** `/health`
4. **Environment** bo'limida:

   | O'zgaruvchi | Qiymat |
   |---|---|
   | `BOT_TOKEN` | BotFather tokeni |
   | `ADMIN_IDS` | dasturchi va buyurtmachi Telegram ID'lari, vergul bilan |
   | `DATABASE_URL` | Supabase Session pooler URI (2-bo'lim) |
   | `BOT_MODE` | `webhook` |
   | `WEBHOOK_SECRET` | tasodifiy satr, faqat `A-Z a-z 0-9 _ -` belgilaridan |
   | `PYTHON_VERSION` | `3.12.8` |

   Servis manzili (`RENDER_EXTERNAL_URL`) Render tomonidan beriladi; kerak bo'lsa `BASE_URL` bilan o'zingiz belgilashingiz mumkin. Webhook ishga tushganda avtomatik o'rnatiladi.
5. Deploy tugagach, botga `/start` yuboring.

## 4. Servisni uyg'oq tutish (cron-job.org)

Render bepul servisi 15 daqiqa so'rov bo'lmasa uxlaydi, Supabase bepul loyihasi esa 7 kun bazaga so'rov bo'lmasa pauzaga tushadi. cron-job.org'da cron job yarating:

- URL: `https://<servis>.onrender.com/ping`
- **Advanced -> Request method: `HEAD`** (javob tanasi bo'lmaydi, shuning uchun "Response data too big" xatosi chiqmaydi - masalan, Render uyg'onayotganda o'zining katta HTML sahifasini qaytarsa ham).
- Jadval: har 10 daqiqada.

`/ping` bazaga bitta kichik so'rov (`SELECT 1 FROM users LIMIT 1`) yuboradi - bu Supabase'ni ham uyg'oq tutadi - va har doim qisqa `ok` qaytaradi (baza ishlamasa ham `200`, xato log'ga yoziladi).
`/health` faqat Render'ning Health Check'i uchun: bazaga murojaat qilmaydi, faqat `OK` qaytaradi.

## 5. Cheklovlar

- Render'ning 750 bepul soat/oy limiti faqat **bitta** doim uyg'oq servisga yetadi. Shu workspace'dagi boshqa bepul servislar uyg'oq tutilmasligi kerak (yoki bot alohida workspace'da bo'lsin).
- Supabase bepul loyihasi 7 kun faolsiz qolsa pauzaga tushadi - dashboard'da **Resume** bosing.
- Har bir redeploy paytida o'sha lahzada test topshirayotgan foydalanuvchining tugallanmagan testi yo'qoladi (saqlangan natijalar bazada qoladi).
- Cron ping ishlamay qolsa, bot uxlaydi; birinchi foydalanuvchi javobni ~1 daqiqa kutadi.
- Qoraqalpoqcha matnlar AI tomonidan yozilgan, til sifati kafolatlanmagan - buyurtmachi tekshirishi kerak. O'ziga ishonch so'rovnomasi va hikoya-o'yin mutaxassis tomonidan tekshirilmagan.
- Shaxsiy ma'lumot: faqat ism, familiya va Telegram username saqlanadi; ular faqat admin'ga ko'rinadi.

## 6. Kontentni tahrirlash

Barcha matnlar `content/*.json` fayllarida. Tahrirlash tartibi: [content/README.md](content/README.md).
