# tz-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/tz-mcp

سرور MCP **فقط‌خواندنی** و غیررسمی برای **[tz.de](https://www.tz.de)** (روزنامهٔ tz، مونشنر tz) — روزنامهٔ عامه‌پسند مونیخ (گروه ایپن)، نام آشنا در مونیخ، تیراژ فروخته‌شده ۹۱٬۴۶۴ نسخه — از طریق فیدهای رسمی RSS (بدون کلید، بدون ورود) و صفحات مقالات که متن کامل آن‌ها از پاراگراف‌های `<article>` رندرشده در سرور می‌آید. تازه‌ترین خبرها، خبرها بر اساس بخش، جست‌وجوی کلیدواژه، خبرها بر اساس نویسنده، فهرست بخش‌ها و متن کامل مقالات. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی، بخشی از «کارخانهٔ MCP آلمان». وابسته به tz.de نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP اضافه کنید (stdio):

```json
{
  "mcpServers": {
    "tz": {
      "command": "uvx",
      "args": ["tz-mcp==0.1.0"]
    }
  }
}
```

یا به‌صورت محلی اجرا کنید: `python -m tz_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------------|
| `tz_latest` | تازه‌ترین خبرهای tz.de (فید اصلی RSS، ۴۰ مورد)، جدیدترین اول — `limit` بین ۱ تا ۴۰. هر مورد عنوان، لینک مقاله، خلاصه، بخش (از مسیر لینک)، نویسنده (dc:creator — در حدود دو سوم موارد خالی)، آدرس تصویر (media:thumbnail، ۱۲۰۰×۶۷۵) و زمان انتشار دارد |
| `tz_section` | تازه‌ترین خبرهای tz.de از یک بخش (فید RSS همان بخش، ۴۰ مورد — سفر ۲۷ مورد) — `section`: `politik`، `sport`، `muenchen`، `bayern`، `deutschland`، `welt`، `wirtschaft`، `stars`، `tv`، `digital`، `gesundheit`، `reise`، `geld`، `meinung`، `verbraucher` یا `auto` («München» به‌عنوان نام مستعار `muenchen` پذیرفته می‌شود)؛ `limit` بین ۱ تا ۴۰. آب‌وهوا (wetter) بخش نیست (فید آن HTTP 200 می‌دهد ولی ۰ مورد دارد) |
| `tz_search_news` | جست‌وجوی خبرهای tz.de با کلیدواژه (عنوان + خلاصه + بخش + نویسنده) در فید اصلی و شانزده فید بخش — `query` (مثلاً «München» یا «Bayern»)، `limit` بین ۱ تا ۴۰. جدیدترین اول، بدون تکرار لینک |
| `tz_by_author` | تازه‌ترین خبرهای tz.de از یک نویسنده (فیلد dc:creator فیدها) در فید اصلی و بخش‌ها — `author` (مثلاً «Timo Keck»، تطابق زیررشته‌ای، بدون حساسیت به بزرگی و کوچکی حروف)، `limit` بین ۱ تا ۴۰. حدود دو سوم موارد فید نویسنده ندارند و هرگز تطابق نمی‌یابند |
| `tz_sections` | بخش‌های tz.de با آدرس فیدهای رسمی RSS آن‌ها — politik, sport, muenchen, bayern, deutschland, welt, wirtschaft, stars, tv, digital, gesundheit, reise, geld, meinung, verbraucher, auto |
| `tz_get_article` | متن کامل یک صفحهٔ مقالهٔ tz.de (پاراگراف‌های `<article>` رندرشده در سرور) — `url`: آدرس مقالهٔ tz.de (‎/wissen/<slug>-zr-<id>.html). عنوان، زمان انتشار، نویسنده (در خبرهای خبرگزاری بدون بایلاین خالی است)، بخش، متن و تعداد واژه‌ها را برمی‌گرداند. صفحهٔ پولی، در صورت وجود، فقط `paywalled: true` با خلاصه را برمی‌گرداند. آدرس‌های فید، صفحهٔ اصلی و لینک‌های خارجی رد می‌شوند |
| `tz_health` | بررسی دسترسی (ok / blocked / error) — یک درخواست مؤدبانه |

خروجی نمونه (`tz_latest` با `limit` برابر ۱):

```json
{"feed_title": "tz - tz", "total_results": 40, "count": 1,
 "items": [
  {"title": "30 Prozent weniger Sterberisiko: So einfach lässt sich das laut Studie mit Gehen erreichen",
   "link": "https://www.tz.de/wissen/schritte-pro-tag-wie-gehtempo-und-sterberisiko-zusammenhaengen-zr-94622700.html",
   "description": "Schrittzahl und Gehtempo hängen mit dem Sterberisiko zusammen. Schon kleine Änderungen könnten zählen – entscheidend ist, was dauerhaft passt.",
   "published": "2026-12-04T10:37:49+00:00",
   "section": "wissen", "author": "",
   "image_url": "https://www.tz.de/assets/images/33/171/33171891-kinderloses-paar-beim-spaziergang-2xmMFlbctDef.jpg"},
  ...]}
```

نکته‌ها:
- سرور فیدهای رسمی **RSS** را می‌خواند — فید اصلی `https://www.tz.de/rssfeed.rdf` (۴۰ مورد، عنوان کانال «tz - tz»، بررسی زنده در ۴ دسامبر ۲۰۲۶) و شانزده فید بخش `https://www.tz.de/<section>/rssfeed.rdf` (هر کدام ۴۰ مورد — سفر ۲۷ مورد: politik, sport, muenchen, bayern, deutschland, welt, wirtschaft, stars, tv, digital, gesundheit, reise, geld, meinung, verbraucher, auto — همه بررسی زنده در ۴ دسامبر ۲۰۲۶؛ فیدهای بخش موارد متفاوتی دارند، فید اصلی فقط در ۵ مورد از ۴۰ مورد با سیاست هم‌پوشانی دارد).
- **موارد فید نویسنده و تصویر دارند، ولی دسته‌بندی ندارند** — بخش از مسیر لینک به دست می‌آید (‎/politik/‎، ‎/sport/fussball/‎ و …). ۱۳ مورد از ۴۰ مورد فید اصلی نویسندهٔ `dc:creator` دارند؛ هر ۴۰ مورد تصویر `media:thumbnail` (۱۲۰۰×۶۷۵) دارند. هر ۴۰ لینک نمونه‌برداری‌شدهٔ فید در tz.de هستند — لینک خارجی دیده نشد، ولی محافظ باقی می‌ماند.
- **متن مقاله، صادقانه:** صفحات tz.de **articleBody در JSON-LD ندارند** (فقط یک بلوک WebPage در هر دو صفحهٔ نمونه) — متن از پاراگراف‌های `<article>` خوانده می‌شود. پاراگراف‌های اضافی حذف می‌شوند: بایلاین «Von: …» / «Von …» (به‌عنوان نویسنده نگه داشته می‌شود — «Von: Timo Keck» در بالای یک صفحه، «Von Gretchen Reynolds.» در پایین صفحهٔ دیگر)، قطعهٔ جاوااسکریپت دکمهٔ اشتراک‌گذاری «KommentareDruckenTeilen…» — که در tz **با اولین `<p>` همراه با زیرنویس تصویر و لید ترکیب شده است، پس کل پاراگراف حذف می‌شود** — و پاراگراف‌های تبلیغاتی («Ihr Qualitäts-Ticket der washingtonpost.com …»، «Unser Newsletter versorgt Sie jeden Abend …»). خلاصه به‌جای پاراگراف لید، از متا دیسکریپشن صفحه می‌آید. اعتبار همکاری («Dieser Artikel entstand in Kooperation mit …» / «Dieser Artikel war zuerst … bei der Washingtonpost.com erschienen …») متن واقعی مقاله است و نگه داشته می‌شود. یک پاراگراف نمونه‌برداری‌شده قطعهٔ تبلیغاتی گالری («Fotostrecke ansehen») را در دل متن واقعی دارد — به‌جای ویرایش جراحی، همان‌طور رها شده است. نمونه‌ها: مقالهٔ Wissen با ۳۱ پاراگراف / ۹۳۶ واژه، مقالهٔ Stars با ۱۰ پاراگراف / ۳۶۲ واژه.
- **تاریخ از تگ `<time datetime="…Z">` می‌آید** (ISO، UTC) — صفحات tz خط تاریخ «Stand:» ندارند.
- **پی‌وال (دفاعی، تأییدنشده):** نه نشانگر «tz+» و نه پرچم dataLayer با نام `isPaywallContent` در هیچ‌یک از دو مقالهٔ نمونه دیده نشد؛ فیدها هم پرچم پولی ندارند — هیچ مقالهٔ پولی برای نمونه‌برداری یافت نشد. شاخهٔ پی‌وال (نشانگر + متن خالی ← `paywalled: true` + خلاصه) پیاده شده و با فیکسچر مصنوعی تست شده است؛ صفحه‌ای بدون متن قابل‌استفاده و بدون نشانگر خطا می‌دهد، هرگز ادعای پی‌وال ساختگی نمی‌سازد.
- **آب‌وهوا بخش نیست:** ‎/wetter/rssfeed.rdf‎ پاسخ HTTP 200 می‌دهد ولی ۰ مورد دارد (بررسی زنده در ۴ دسامبر ۲۰۲۶).
- **صفحهٔ ویدیویی نیست:** در هیچ فیدی لینک ویدیو یافت نشد (هر ۴۰ لینک فید اصلی به `.html` ختم می‌شوند) — شاخهٔ ویدیو وجود ندارد.
- **یادداشت نام:** `tz-mcp` در PyPI آزاد است؛ نام `tz-mcp` در npm متعلق به ابزار نام‌شابه و نامرتبط منطقهٔ زمانی (`@nopilot/tz-mcp`، latbert) است و رجیستری رسمی `io.github.latbert/tz-mcp` را فهرست می‌کند — مسیری متفاوت، شبیه برخورد npm در zeit-mcp. این سرور `io.github.mohammad-abbasi-sh/tz-mcp` است، فقط برای خبرهای tz.de.
- داده‌ها: فیدهای عمومی RSS و صفحات مقالات tz.de — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — آفلاین، فیدهای واقعی ضبط‌شده (اصلی ۴۰ مورد، سیاست ۴۰ مورد) به‌علاوهٔ دو صفحهٔ واقعی مقاله (Wissen، Stars) و یک فیکسچر مصنوعی پی‌وال را تجزیه می‌کند
- `tests/test_live.py` — درخواست‌های زندهٔ محتاطانه به tz.de

تست‌ها: ۳۳ از ۳۳ سبز (۲۵ آفلاین + ۸ زنده، ۴ دسامبر ۲۰۲۶).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری نیازمند مجوز جداگانه است (به LICENSE مراجعه کنید).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
