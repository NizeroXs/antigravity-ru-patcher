# وصلهٔ منطقه و ترجمهٔ روسی Antigravity

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

این مجموعه برای **Antigravity App 2.37.0** در **Windows 10 و 11 x64**، **Linux x64 / ARM64** و نسخهٔ آزمایشی **macOS Intel / Apple Silicon** طراحی شده است. می‌توانید وصلهٔ منطقه (`Patch`) را به تنهایی یا همراه با ترجمهٔ روسی رابط کاربری (`Patch-RU`) نصب کنید. نصب‌کننده‌ها با طراحی **iOS 27 Liquid Glass** ساخته شده‌اند و از نصب مجدد، جابه‌جایی بین دو نسخه (`Patch` ↔ `Patch-RU`) و بازگردانی کامل پشتیبانی می‌کنند.

> **برای کاربران در کشورهای پشتیبانی‌نشده:** معمولاً به یک VPN فعال نیاز دارید. در فهرست رسمی Antigravity نام کشورهای ایران، روسیه، بلاروس، چینِ سرزمین اصلی، سوریه، افغانستان، کرهٔ شمالی، میانمار و کوبا دیده نمی‌شود (هنگ‌کنگ، ماکائو و تایوان جداگانه در فهرست آمده‌اند). Google کشور حساب کاربری و موقعیت مکانی را در نظر می‌گیرد و کارکرد موفق حساب و پاسخ‌دهی مدل‌ها به بررسی Google بستگی دارد. [فهرست رسمی Google](https://antigravity.google/docs/faq).

## حامی مالی

🌐 VPN برای Gemini، NotebookLM و Antigravity. این سرویس فهرست سفید (allowlist)، سرورهای متعدد ارائه می‌دهد و می‌توان از آن برای تغییر منطقهٔ Epic Games Store نیز استفاده کرد. عملکرد این VPN با Antigravity و سرویس‌های یادشده بررسی شده و کارکرد آن تضمین‌شده است.

- [باز کردن ربات تلگرام](https://t.me/Geodema_bot?start=p_aa8d022b)
- [باز کردن وب‌سایت VPN](https://magnit.help/paa8d022b)

## کدام فایل را دانلود کنیم

در بخش **Assets** در صفحهٔ انتشار، فایل متناسب با سیستم خود را انتخاب کنید.

| سیستم | فقط وصلهٔ منطقه | وصله همراه با زبان روسی |
| --- | --- | --- |
| Windows 10/11, x64 | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |
| Linux, x64 | `Antigravity-Patch-2.37.0-Linux-x64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-x64.zip` |
| Linux, ARM64 | `Antigravity-Patch-2.37.0-Linux-arm64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-arm64.zip` |
| macOS, Intel | `Antigravity-Patch-2.37.0-macOS-x64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-x64-EXPERIMENTAL.zip` |
| macOS, Apple Silicon | `Antigravity-Patch-2.37.0-macOS-arm64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-arm64-EXPERIMENTAL.zip` |

در **Windows** به هیچ پیش‌نیاز اضافه‌ای نیاز نیست. در **Linux** به Python 3 و Tkinter (`python3-tk`) نیاز است. در **macOS** **به Python 3 نیازی نیست** (از ابزارهای داخلی JXA و WebKit استفاده می‌شود)، اما نصب‌کننده همچنان آزمایشی (`EXPERIMENTAL`) است: امضای Google را با امضای محلی ad-hoc جایگزین می‌کند و پس از تأیید شما، بررسی کتابخانه‌های بارگذاری‌شده را تضعیف می‌کند (`disable-library-validation`). دکمه‌های نصب‌کننده در همهٔ سیستم‌ها یکسان (`УСТАНОВИТЬ`، `ВОССТАНОВИТЬ`، `Выбрать…`) و فعلاً به زبان روسی هستند.

## نصب

1. [صفحهٔ انتشارها](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest) را باز کنید.
2. بستهٔ **فقط وصله** (`Patch`) یا **وصله همراه با ترجمهٔ روسی** (`Patch-RU`) را دانلود کنید.
3. برنامهٔ Antigravity را ببندید (در macOS به‌طور کامل با `Cmd+Q`).
4. **بایگانی ZIP را به‌طور کامل** در یک پوشهٔ جداگانه استخراج کنید (فایل‌ها را مستقیماً از داخل آرشیو اجرا نکنید).
   - **Windows:** روی فایل ZIP راست‌کلیک کنید ← **«Extract All»**.
   - **Linux:** آرشیو را استخراج کنید و در صورت نیاز مجوز اجرا را برای `УСТАНОВИТЬ.sh` فعال کنید (`chmod +x УСТАНОВИТЬ.sh` یا از طریق ویژگی‌های فایل).
   - **macOS:** اگر Gatekeeper اجرای `УСТАНОВИТЬ.command` را مسدود کرد، با راست‌کلیک گزینهٔ **«Open»** را بزنید (یا در پوشهٔ استخراج‌شده دستور `xattr -dr com.apple.quarantine .` را اجرا کنید).
5. پوشهٔ استخراج‌شده را باز کنید و **УСТАНОВИТЬ.vbs** را در Windows، **УСТАНОВИТЬ.sh** را در Linux یا **УСТАНОВИТЬ.command** را در macOS اجرا کنید. در صورت نیاز پوشهٔ نصب (یا `Antigravity.app`) را با دکمهٔ **«Выбрать…»** انتخاب کنید و **«УСТАНОВИТЬ»** را بزنید (در macOS هشدار تغییر امضا را نیز تأیید کنید).
6. پس از نمایش پیام موفقیت، Antigravity را اجرا کنید.

Google کشورهایی مانند ایران، روسیه و بلاروس را در فهرست کشورهای پشتیبانی‌شده قرار نداده است. VPN و این وصله روش رسمی دسترسی نیستند و دسترسی به مدل‌ها به بررسی حساب و سرویس Google بستگی دارد. [راهنمای Antigravity](https://antigravity.google/docs/faq).

## بازگردانی نسخهٔ اصلی

Antigravity را ببندید، دوباره نصب‌کننده را از پوشهٔ استخراج‌شده باز کنید و دکمهٔ **«ВОССТАНОВИТЬ»** را بزنید. برای بازگردانی از نسخه‌های پشتیبان کاملی که هنگام نصب ذخیره شده‌اند استفاده می‌شود (در macOS همراه با امضای اصلی Google و گواهی Developer ID).

## سازگاری و بررسی‌ها

- نسخهٔ پشتیبانی‌شده **Antigravity App 2.37.0** است. نسخه‌های دیگر ممکن است فایل‌های متفاوتی داشته باشند؛ نصب‌کننده نسخه و مجموع‌های کنترلی (checksum) را بررسی می‌کند و در صورت عدم تطابق متوقف می‌شود. پس از به‌روزرسانی Antigravity به نسخهٔ جدید این مجموعه نیاز خواهید داشت.
- **Windows 10 و 11 x64:** نصب واقعی هر دو گزینه (`Patch` و `Patch-RU`)، نصب مجدد، تغییر گزینه، بازگردانی، مسدودسازی هنگام نبود مجوز نوشتن، رابط گرافیکی و ترجمهٔ رابط کاربری از جمله **نکته‌ها و راهنماهای گروه‌های مدل و محدودیت سهمیه‌ها (quota)** بررسی شده است.
- **Linux x64 و ARM64:** به Python 3 با ماژول `python3-tk`، محیط گرافیکی (X11/Wayland) و مجوز نوشتن در پوشهٔ برنامه نیاز دارد (اگر برنامه در مسیر سیستمی است با `sudo` اجرا کنید؛ نسخه‌های پشتیبان در پوشهٔ خانگی کاربر فراخوان `~/.local/share/antigravity-ru-patcher` ذخیره می‌شوند). نصب، تکرار، جابه‌جایی و بازگردانی بین دو نسخه و اجرای رابط گرافیکی Liquid Glass در GitHub Actions روی `ubuntu-24.04` (x64) و `ubuntu-24.04-arm` (ARM64) زیر `Xvfb` آزمایش شده است.
- **macOS Intel و Apple Silicon — آزمایشی:** **به Python 3 نیازی نیست.** نصب‌کننده مجوز نوشتن را بررسی می‌کند (اگر `/Applications` در دسترس نیست، `Antigravity.app` را به `~/Applications` منتقل کنید)، یک نسخهٔ پشتیبان کامل از `.app` در `~/Library/Application Support/Antigravity-Patcher/Backups/2.37.0/` ذخیره می‌کند، قرنطینه را به‌طور خودکار از `runtime/node` همراه بسته برمی‌دارد، امضای Google را با امضای محلی ad-hoc جایگزین می‌کند و `com.apple.security.cs.disable-library-validation` را اضافه می‌نماید. در GitHub Actions (`macos-15` Apple Silicon و `macos-15-intel` x64) موارد زیر تأیید شده‌اند: هر دو نوع نصب، نصب مجدد، تغییر نسخه، بازگردانی با احیای دقیق امضای Google (`codesign --verify --deep --strict` و `spctl --assess` با وضعیت `Notarized Developer ID`)، اجرای رابط کاربری `WKWebView`، اجرای ۲۰ ثانیه‌ای `Antigravity` + `language_server` بدون خطا و کرش، ثبت طرح نشانی `antigravity://` و کار با `Keychain` ایزوله‌شده. با این حال، به‌دلیل تغییر امضا (`cdhash`)، مدخل‌های فعلی Keychain (`Antigravity Safe Storage`) ممکن است دوباره درخواست مجوز کنند و ورود تعاملی با حساب واقعی Google در macOS آزمایش نشده است. جزئیات بیشتر در [macos/README.md](macos/README.md).
- متون وب‌سایت‌های جانبی، افزونه‌های دلخواه و پیام‌های سرور ممکن است همچنان به زبان انگلیسی باقی بمانند.
- عملکرد ورود به حساب و دسترسی به مدل‌ها به حساب کاربری و سرویس Google بستگی دارد و اعمال وصله به‌تنهایی دسترسی به سرویس را تضمین نمی‌کند.

## شیوهٔ کار

وصلهٔ منطقه ۲۳ مورد از رشتهٔ `ineligible` را در فایل محلی `language_server` با رشته‌ای هم‌طول جایگزین می‌کند. برخی از این موارد به سهمیه‌ها (quota) و طرح‌ها مربوط می‌شوند و تأثیر احتمالی آن بر این قابلیت‌ها به‌طور کامل بررسی نشده است. نصب‌کننده نسخه، مجموع کنترلی اصلی و نتیجه را بررسی کرده و فایل اصلی را برای بازگردانی نگه می‌دارد.

در نسخهٔ همراه با ترجمه (`Patch-RU`)، بومی‌ساز واژه‌نامه و موتور ترجمه را به `app.asar` برنامه اضافه می‌کند (از جمله ترجمهٔ گفتگوها، سهمیه‌ها و راهنماهای گروه‌های مدل). فایل اصلی برای بازیابی ذخیره می‌شود و داده‌های پروژه‌ها و گفتگوهای شما تغییر داده نمی‌شوند.

## قدردانی و پروژه‌های منبع

در ترجمهٔ روسی از موتور و واژه‌نامه‌های پروژه‌های [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735)، [antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985) و [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9) استفاده شده است. پروژهٔ [Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) به‌عنوان منبع فهرست رشته‌ها و ایده‌های بومی‌سازی به کار رفته است. پیش‌نویس بخشی از رشته‌های تکمیلی به‌صورت محلی با مدل [Argos Translate](https://github.com/argosopentech/argospm-index) تولید و سپس ویرایش شده است.

متن مجوزهای پروژه‌های بالادستی در پوشهٔ `localization/upstream` قرار دارد.
