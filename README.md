# 🐾 DogyHop

ربات تلگرامی بازی اقتصادی/رقابتی گروهی، ساخته شده با **Python** و **Aiogram 3.29.1**.

## ساختار پروژه

```
dogyhop/
├── main.py                # نقطه ورود، ساخت Bot/Dispatcher و ثبت روترها
├── config.py               # همه‌ی تنظیمات و ثابت‌های بازی (قابل تغییر بدون لمس handlerها)
├── database.py              # لایه دیتابیس (SQLite با aiosqlite)
├── requirements.txt
├── .env.example
├── handlers/
│   ├── common.py           # /start /help + مسدودسازی دستورات دیگر در پیوی
│   ├── economy.py          # پاداش پیام، /balance /daily /work /crime /rob
│   ├── profile.py          # /profile /top /mission /achievements
│   ├── shop.py              # /shop /inventory + خرید با دکمه شیشه‌ای
│   ├── games.py              # /coinflip /duel /giveaway
│   └── admin.py             # /addcoin /removecoin /setlevel /ban /unban /reset
└── utils/
    ├── cooldown.py          # ضد اسپم پاداش پیام (حافظه‌ای)
    ├── formatting.py        # فرمت مبلغ، منشن، progress bar
    └── permissions.py       # تشخیص ادمین بودن (سراسری یا ادمین گروه)
```

## نصب و راه‌اندازی

```bash
cd dogyhop
python -m venv venv
source venv/bin/activate      # ویندوز: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

فایل `.env` را باز کن و `BOT_TOKEN` را با توکن ربات خودت (از @BotFather) پر کن.
اگر می‌خواهی خودت به‌عنوان ادمین سراسری ربات باشی (حتی بدون ادمین گروه بودن)،
آیدی عددی تلگرامت را به `ADMIN_IDS` در `.env` اضافه کن (با کاما جدا کن اگر چندتاست):

```
ADMIN_IDS=123456789,987654321
```

سپس اجرا کن:

```bash
python main.py
```

## نکات مهم معماری

- **جداسازی خصوصی/گروه:** روتر `common` همیشه `/start` و `/help` را پاسخ می‌دهد.
  همه‌ی روترهای دیگر (`economy`, `profile`, `shop`, `games`, `admin`) با
  `router.message.filter(F.chat.type.in_({"group", "supergroup"}))` فقط داخل
  گروه فعال می‌شوند؛ در نتیجه در چت خصوصی هیچ‌کدام از دستورات بازی اجرا
  نمی‌شوند و کاربر پیام «فقط داخل گروه‌ها» را از `common.py` می‌بیند.
- **ضد اسپم:** `utils/cooldown.py` یک دیکشنری حافظه‌ای نگه می‌دارد که آخرین
  زمان پاداش هر کاربر در هر گروه را ثبت می‌کند؛ فقط هر
  `MESSAGE_REWARD_COOLDOWN_SECONDS` (پیش‌فرض ۶۰ ثانیه) یک‌بار HopCoin و XP
  می‌دهد، ولی شمارش پیام برای ماموریت‌ها و دستاوردها همیشه انجام می‌شود.
- **دیتابیس:** فعلاً SQLite (`database.py`) با کلید ترکیبی `(user_id, chat_id)`
  یعنی موجودی/لول هر کاربر مخصوص همان گروه است. اگر بعداً به PostgreSQL نیاز
  شد، فقط کافیست توابع داخل `database.py` با همان امضا بازنویسی شوند و بقیه‌ی
  پروژه دست‌نخورده می‌ماند.
- **توسعه‌پذیری:** هر دسته از دستورات در یک فایل جدا و هر فایل یک `Router`
  مستقل دارد که در `main.py` با `dp.include_router(...)` ثبت می‌شود؛ افزودن
  قابلیت جدید یعنی فقط یک فایل جدید در `handlers/` بساز و روترش را در
  `main.py` اضافه کن.

## چیزهایی که می‌توان بعداً اضافه کرد

- اعمال واقعی آیتم‌های خریداری‌شده (مثلاً `xp_boost` باید واقعاً XP را ۲ برابر کند)
- سیستم Boost با انقضای زمان‌دار (نیاز به ستون expiry در دیتابیس)
- ماموریت‌های متنوع‌تر (نه فقط تعداد پیام)
- پنل وب یا دستور `/settings` برای ادمین‌ها جهت تنظیم مقادیر config به‌ازای هر گروه
- Migration به PostgreSQL برای دیپلوی در مقیاس بزرگ
