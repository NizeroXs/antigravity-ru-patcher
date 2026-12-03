# د Antigravity د سیمې پېچ او روسي ژباړه

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

دا بسته پر **Windows 10 او 11 x64**، **Linux x64 / ARM64** او د **macOS Intel / Apple Silicon** د ازمایښتي نسخې لپاره د **Antigravity App 2.37.0** پر مخ چمتو شوې ده. تاسو کولی شئ د سیمې پېچ (`Patch`) جلا او یا له روسي انټرفېس ژباړې سره یوځای (`Patch-RU`) نصب کړئ. د نصب پروګرامونه د **iOS 27 Liquid Glass** په بڼه جوړ شوي دي، او د بیا نصب، د نسخې د بدلولو (`Patch` ↔ `Patch-RU`) او بشپړ بېرته راوستلو ملاتړ کوي.

> **د هغو هېوادونو د کاروونکو لپاره چې ملاتړ نه لري:** معمولاً یو فعال VPN ته اړتیا وي. د Antigravity په رسمي لېست کې افغانستان، ایران، روسیه، بېلاروس، د چین اصلي خاوره، سوریه، شمالي کوریا، میانمار او کیوبا نشته. Google د حساب هېواد او جغرافیایي موقعیت په پام کې نیسي. د حساب بریالی کار او د ماډلونو ځوابونه د Google پر ارزونې پورې اړه لري. [د Google رسمي لېست](https://antigravity.google/docs/faq).

## سپانسر

🌐 د Gemini، NotebookLM او Antigravity لپاره VPN. دا خدمت د اجازې لېستونه (allowlists) او ګڼ سرورونه وړاندې کوي، او د Epic Games Store د سیمې د بدلولو لپاره هم کارول کېدای شي. د Antigravity او یادو خدماتو سره د دې VPN کارکردګي ازمویل شوې او تضمین شوې ده.

- [د Telegram بوټ پرانیستل](https://t.me/Geodema_bot?start=p_aa8d022b)
- [د VPN وېبپاڼه پرانیستل](https://magnit.help/paa8d022b)

## کوم فایل کښته کړئ

د خپرونې په پاڼه کې د **Assets** په برخه کې د خپل سیستم لپاره مناسب فایل غوره کړئ.

| سیستم | یوازې د سیمې پېچ | پېچ او روسي ژبه |
| --- | --- | --- |
| Windows 10/11, x64 | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |
| Linux, x64 | `Antigravity-Patch-2.37.0-Linux-x64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-x64.zip` |
| Linux, ARM64 | `Antigravity-Patch-2.37.0-Linux-arm64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-arm64.zip` |
| macOS, Intel | `Antigravity-Patch-2.37.0-macOS-x64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-x64-EXPERIMENTAL.zip` |
| macOS, Apple Silicon | `Antigravity-Patch-2.37.0-macOS-arm64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-arm64-EXPERIMENTAL.zip` |

پر **Windows** هېڅ اضافي اړتیا نشته. پر **Linux** باید Python 3 او Tkinter (`python3-tk`) شتون ولري. پر **macOS** **Python 3 ته اړتیا نشته** (داخلي JXA او WebKit کارول کېږي)، خو نصبوونکی لا هم ازمایښتي (`EXPERIMENTAL`) دی: د Google لاسلیک په ځايي ad-hoc لاسلیک بدلوي او ستاسو له تایید وروسته د بارېدونکو کتابتونونو پلټنه کمزورې کوي (`disable-library-validation`). په ټولو سیستمونو کې د نصب پروګرام تڼۍ یو ډول دي (`УСТАНОВИТЬ`، `ВОССТАНОВИТЬ`، `Выбрать…`) او دا مهال په روسي ژبه دي.

## نصب

1. د [خپرونو پاڼه](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest) پرانیزئ.
2. **یوازې د پېچ** (`Patch`) یا **د پېچ او روسي ژباړې** (`Patch-RU`) ارشیف کښته کړئ.
3. Antigravity بنده کړئ (پر macOS په بشپړ ډول د `Cmd+Q` له لارې).
4. **ZIP ارشیف په بشپړه توګه** په یوه جلا فولډر کې له فشاره وباسئ (فایلونه نېغ په نېغه له ارشیف څخه مه چلوئ).
   - **Windows:** پر ZIP فایل ښی کلیک وکړئ ← **«Extract All»**.
   - **Linux:** ارشیف خلاص کړئ او که اړتیا وي `УСТАНОВИТЬ.sh` ته د اجرا اجازه ورکړئ (`chmod +x УСТАНОВИТЬ.sh` یا د فایل له ځانګړتیاوو څخه).
   - **macOS:** که Gatekeeper د `УСТАНОВИТЬ.command` مخه نیسي، پرې ښی کلیک وکړئ ← **«Open»** (یا په خلاص شوي فولډر کې `xattr -dr com.apple.quarantine .` اجرا کړئ).
5. خلاص شوی فولډر پرانیزئ او پر Windows **УСТАНОВИТЬ.vbs**، پر Linux **УСТАНОВИТЬ.sh** یا پر macOS **УСТАНОВИТЬ.command** وچلوئ. که اړتیا وي د **«Выбрать…»** تڼۍ له لارې د نصب فولډر (یا `Antigravity.app`) وټاکئ او **«УСТАНОВИТЬ»** کېکاږئ (پر macOS د لاسلیک د بدلون خبرداری هم تایید کړئ).
6. د بریا له پیغام وروسته Antigravity پیل کړئ.

Google افغانستان، ایران، روسیه، بېلاروس او ورته هېوادونه د ملاتړ شویو هېوادونو په لېست کې نه شمېري. VPN او دا پېچ د لاسرسي رسمي لاره نه ده، او ماډلونو ته لاسرسی د حساب او Google خدمت پر ارزونې پورې اړه لري. [د Antigravity لارښود](https://antigravity.google/docs/faq).

## اصلي حالت بېرته راوستل

Antigravity بنده کړئ، له خلاص شوي فولډر څخه نصبوونکی بیا پرانیزئ او **«ВОССТАНОВИТЬ»** کېکاږئ. د بېرته راوستلو لپاره هغه بشپړ بیک اپونه کارول کېږي چې د نصب پر مهال جوړ شوي (پر macOS د Google اصلي لاسلیک او د Developer ID تایید په ګډون).

## سازګاري او ازموینې

- یوازې **Antigravity App 2.37.0** ملاتړ کېږي. بله نسخه ښايي بېل فایلونه ولري؛ نصبوونکی نسخه او د فایلونو checksums ګوري او د توپیر په صورت کې درېږي. د Antigravity له تازه کېدو وروسته به د نوې نسخې لپاره بل کمپلېکټ ته اړتیا وي.
- **Windows 10 او 11 x64:** د دواړو بڼو (`Patch` او `Patch-RU`) ریښتینی نصب، بیا نصب، د بڼې بدلول، بېرته راوستل، د لیکلو د اجازې نشتوالي پر مهال بندول، بصري انټرفېس او د **ماډل ګروپونو او د کوټا (quota) محدودیتونو لارښوونو/ټولټیپونو** په ګډون د انټرفېس ژباړه ازمویل شوې ده.
- **Linux x64 او ARM64:** Python 3 له `python3-tk` ماډول سره، ګرافیکي ډېسکتاپ (X11/Wayland) او د پروګرام فولډر ته د لیکلو اجازه پکار ده (که پروګرام په سیسټمي فولډر کې وي له `sudo` سره یې وچلوئ؛ بیک اپونه د اصلي کاروونکي په کورني فولډر `~/.local/share/antigravity-ru-patcher` کې خوندي کېږي). نصب، تکرار، د نسخو ترمنځ بدلول/بېرته راوستل او د Liquid Glass انټرفېس چلول په GitHub Actions کې پر `ubuntu-24.04` (x64) او `ubuntu-24.04-arm` (ARM64) تر `Xvfb` لاندې تایید شوي دي.
- **macOS Intel او Apple Silicon — ازمایښتي:** **Python 3 ته اړتیا نشته.** نصبوونکی د لیکلو اجازه ګوري (که `/Applications` د لاسرسي وړ نه وي، `Antigravity.app` فایل `~/Applications` ته ولېږدوئ)، د `.app` بشپړه کاپي په `~/Library/Application Support/Antigravity-Patcher/Backups/2.37.0/` کې ساتي، له شامل شوي `runtime/node` څخه په اتومات ډول quarantine لېرې کوي، د Google لاسلیک په ځايي ad-hoc لاسلیک بدلوي او `com.apple.security.cs.disable-library-validation` زیاتوي. په GitHub Actions (`macos-15` Apple Silicon او `macos-15-intel` x64) کې تایید شوي دي: د نصب دواړه بڼې، بیا نصب، د بڼې بدلول، د Google لاسلیک له دقیق بېرته راوستلو سره اوړون (`codesign --verify --deep --strict` او `spctl --assess` `Notarized Developer ID`)، د `WKWebView` ګرافیکي کړکۍ پیل، د ۲۰ ثانیو لپاره د `Antigravity` + `language_server` چلېدل بې له خرابۍ، د `antigravity://` URL سکیم ثبت، او له جلا شوې `Keychain` سره کار. خو د لاسلیک (`cdhash`) د بدلون له امله، د Keychain اوسني ریکارډونه (`Antigravity Safe Storage`) ښايي بیا اجازه وغواړي، او پر macOS له ریښتیني Google حساب سره تعاملي OAuth ننوتل نه دي ازمویل شوي. نور جزییات په [macos/README.md](macos/README.md) کې وګورئ.
- د بهرنیو وېبپاڼو متنونه، خپلواک پلګینونه او د سرور پیغامونه ښايي په انګلیسي پاتې شي.
- ننوتل او ماډلونو ته لاسرسی د Google پر حساب او خدمت پورې اړه لري؛ یوازې د پېچ لګول خدمت ته لاسرسی نه تضمینوي.

## دا څنګه کار کوي

د سیمې پېچ په ځايي `language_server` فایل کې د `ineligible` ۲۳ ځایونه د هماغه اوږدوالي په بل متن بدلوي. په دوی کې ځینې برخې له کوټا (quota) او پلانونو سره تړاو لري، نو پر دې ځانګړتیاوو احتمالي اغېز په بشپړه توګه نه دی څېړل شوی. نصبوونکی نسخه، اصلي checksum او پایله چک کوي او اصلي فایل د بېرته راوستلو لپاره ساتي.

له ژباړې سره په بسته (`Patch-RU`) کې، ژباړن د نصب شوي پروګرام په `app.asar` کې قاموس او د ژباړې ماشین زیاتوي (په شمول د ډیالوګونو، کوټا او د ماډل ګروپونو د لارښوونو ژباړه). اصلي فایل د بېرته راوستلو لپاره خوندي کېږي او ستاسو د پروژو یا خبرو اترو معلومات نه بدلېږي.

## مننه او سرچینې پروژې

په روسي ژباړه کې د [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735)، [antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985) او [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9) پروژو ماشین او قاموسونه کارول شوي دي. [Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) د متنونو د لېست او د ځایی کولو د نظرونو سرچینه وه. د ځینو اضافي متنونو لومړنۍ مسودې په ځايي ډول د [Argos Translate](https://github.com/argosopentech/argospm-index) ماډل په مرسته جوړې شوې او بیا ایډېټ شوې دي.

د اصلي پروژو د جوازونو متنونه په `localization/upstream` فولډر کې شتون لري.
