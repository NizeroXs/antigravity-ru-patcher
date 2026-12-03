# رقعة المنطقة والترجمة الروسية لـ Antigravity

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

هذه الحزمة مخصّصة لتطبيق **Antigravity App 2.37.0** على أنظمة **Windows 11 / 10 x64** وجميع أجهزة Apple Mac (**macOS Apple Silicon وIntel**، بإصدار تجريبي `EXPERIMENTAL`). يمكنك تثبيت الرقعة الإقليمية (`Patch`) وحدها أو مرفقةً بترجمة الواجهة إلى الروسية (`Patch-RU`). تأتي أدوات التثبيت بتصميم **iOS 27 Liquid Glass** فائق الوضوح فوق خلفية كوكب OLED وتدعم إعادة التثبيت، والتبديل بين الخيارين (`Patch` ↔ `Patch-RU`)، والاستعادة الكاملة للنسخة الأصلية.

> **للمستخدمين في البلدان غير المدعومة:** يلزم عادةً استخدام VPN فعّال. لا تشمل قائمة Antigravity الرسمية كلاً من سوريا وإيران وروسيا وبيلاروسيا والصين القارية وأفغانستان وكوريا الشمالية وميانمار وكوبا (بينما تُدرج هونغ كونغ وماكاو وتايوان بصورة منفصلة). تأخذ Google بلد الحساب والموقع الجغرافي في الحسبان، ويعتمد عمل الحساب واستجابة النماذج على تحقق Google. [قائمة Google الرسمية](https://antigravity.google/docs/faq).

## الراعي

🌐 VPN لخدمات Gemini وNotebookLM وAntigravity. توفّر الخدمة قوائم سماح وخوادم متعددة، ويمكن استخدامها لتغيير منطقة متجر Epic Games Store. تم التحقق من عمل شبكة الـ VPN هذه مع Antigravity والخدمات المذكورة أعلاه، وهي مضمونة العمل.

- [فتح روبوت Telegram](https://t.me/Geodema_bot?start=p_aa8d022b)
- [فتح موقع VPN](https://magnit.help/paa8d022b)

## ما الملف الذي يجب تنزيله

في قسم **Assets** على صفحة الإصدار، اختر الملف المناسب لنظامك.

| النظام | الرقعة الإقليمية فقط | الرقعة مع اللغة الروسية |
| --- | --- | --- |
| Windows 11 / 10, x64 | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |
| macOS, Apple Silicon (M1–M4+) | `Antigravity-Patch-2.37.0-macOS-arm64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-arm64-EXPERIMENTAL.zip` |
| macOS, Intel (x64) | `Antigravity-Patch-2.37.0-macOS-x64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-x64-EXPERIMENTAL.zip` |

على **Windows** لا يلزم أي متطلبات إضافية. على **macOS** **لا يلزم Python 3** (إذ تُستخدم أداة JXA المدمجة مع مربع حوار Cocoa البسيط والقياسي `NSAlert`)، غير أن المثبّت لا يزال تجريبياً (`EXPERIMENTAL`): فهو يستبدل توقيع Google بتوقيع محلي (ad-hoc) ويُضعف التحقق من المكتبات المحمّلة (`disable-library-validation`) بعد موافقتك. أزرار المثبّت موحّدة عبر النظامين (`УСТАНОВИТЬ` و`ВОССТАНОВИТЬ` و`Выбрать…`) وتظهر حالياً باللغة الروسية.

## التثبيت

1. افتح [صفحة الإصدارات](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest).
2. نزّل حزمة **الرقعة فقط** (`Patch`) أو **الرقعة مع التعريب الروسي** (`Patch-RU`).
3. أغلق Antigravity (على macOS أغلق التطبيق تماماً عبر `Cmd+Q`).
4. **فك ضغط أرشيف ZIP بالكامل** في مجلد مستقل (لا تشغّل الملفات من داخل الأرشيف مباشرة).
   - **Windows:** انقر بزر الفأرة الأيمن على ملف ZIP ← **«استخراج الكل»**.
   - **macOS:** إذا منع Gatekeeper تشغيل `УСТАНОВИТЬ.command`، انقر بزر الفأرة الأيمن ← **«فتح»** (أو نفّذ `xattr -dr com.apple.quarantine .` داخل المجلد المفكوك).
5. افتح المجلد المفكوك وشغّل **УСТАНОВИТЬ.vbs** على Windows أو **УСТАНОВИТЬ.command** على macOS. عند الحاجة حدّد مجلد التثبيت (أو `Antigravity.app`) عبر زر **«Выбрать…»** ثم اضغط **«УСТАНОВИТЬ»** (على macOS وافق أيضاً على تحذير تغيير التوقيع).
6. بعد ظهور رسالة النجاح، شغّل Antigravity.

لا تصنّف Google دولاً مثل سوريا وإيران وروسيا وبيلاروسيا ضمن الدول المدعومة. لا يُعد الـ VPN والرقعة وسيلة وصول رسمية، ويعتمد الوصول إلى النماذج على تحقق الحساب وخدمة Google. [الأسئلة الشائعة لـ Antigravity](https://antigravity.google/docs/faq).

## استعادة النسخة الأصلية

أغلق Antigravity، ثم أعد فتح المثبّت من المجلد المفكوك واضغط **«ВОССТАНОВИТЬ»**. تُستخدم للاستعادة النسخ الاحتياطية الكاملة التي أُنشئت أثناء التثبيت (بما في ذلك توقيع Google الأصلي وتوثيق Developer ID على macOS).

## التوافق والاختبارات

- يدعم التطبيق **Antigravity App 2.37.0**. قد تحتوي الإصدارات الأخرى على ملفات مختلفة؛ يتحقق المثبّت من الإصدار وبصمات الملفات ويتوقف عند عدم التطابق. بعد تحديث Antigravity ستحتاج إلى إصدار جديد من الحزمة.
- **Windows 11 و10 x64:** تم التحقق فعلياً من تثبيت الخيارين (`Patch` و`Patch-RU`)، وإعادة التثبيت، وتبديل الخيار، والاستعادة، والمنع عند غياب صلاحيات الكتابة، واستجابة الأزرار للنقرات، والواجهة الرسومية، وترجمة الواجهة بما يشمل **تلميحات مجموعات النماذج وحدود الحصص (quota)**. يحافظ السكربت على توافق PowerShell 4.0 / WPF لأنظمة Windows 8/8.1 (بينما يتطلب Antigravity نفسه Windows 10/11 ولا يدعم Windows 7).
- **macOS (جميع أجهزة Mac: Apple Silicon وIntel) — تجريبي:** **لا يلزم Python 3.** يتحقق المثبّت من صلاحية الكتابة (إذا كان `/Applications` محمياً، انقل `Antigravity.app` إلى `~/Applications`)، ويحفظ نسخة احتياطية كاملة من `.app` في `~/Library/Application Support/Antigravity-Patcher/Backups/2.37.0/`، ويزيل الحجر (`quarantine`) تلقائياً عن `runtime/node` المدمج، ويستبدل توقيع Google بتوقيع محلي (ad-hoc) مع إضافة `com.apple.security.cs.disable-library-validation`. في GitHub Actions (`macos-15` لـ Apple Silicon و`macos-15-intel` لـ x64) تم تأكيد ما يلي: كلا خياري التثبيت، وإعادة التثبيت، وتبديل الخيار، والاستعادة مع استرجاع توقيع Google بدقة (`codesign --verify --deep --strict` و`spctl --assess` بصفته `Notarized Developer ID`)، ومربع الحوار القياسي `NSAlert`، وتشغيل `Antigravity` + `language_server` لمدة 20 ثانية دون أعطال، وتسجيل مخطط الروابط `antigravity://`، والعمل مع `Keychain` معزولة. ومع ذلك، وبسبب تغيّر التوقيع (`cdhash`)، قد تطلب مدخلات Keychain الحالية (`Antigravity Safe Storage`) إعادة منح الإذن، كما لم يُختبر تسجيل الدخول التفاعلي بحساب Google حقيقي عبر OAuth على macOS. التفاصيل في [macos/README.md](macos/README.md).
- قد تبقى نصوص المواقع الخارجية والإضافات العشوائية ورسائل الخادم باللغة الإنجليزية.
- يعتمد تسجيل الدخول والوصول إلى النماذج على حساب المستخدم وخدمة Google، وتطبيق الرقعة وحده لا يضمن الوصول إلى الخدمة.

## آلية العمل

تستبدل الرقعة الإقليمية 23 موضعاً للسلسلة `ineligible` في ملف `language_server` المحلي بسلسلة مساوية لها في الطول. يرتبط بعض هذه المواضع بالحصص والخطط، لذا لم يُدرس التأثير المحتمل على تلك الميزات بشكل كامل. يتحقق المثبّت من الإصدار وبصمة الملف الأصلية والنتيجة النهائية، ويحتفظ بالملف الأصلي للاستعادة.

في حزمة الترجمة (`Patch-RU`)، يضيف المعرّب القاموس ومحرك الترجمة إلى ملف `app.asar` داخل التطبيق المثبّت (بما في ذلك ترجمة الحوارات والحصص وتلميحات مجموعات النماذج). يُحفظ الملف الأصلي للاستعادة، ولا يتم تعديل بيانات مشاريعك أو محادثاتك.

## الشكر والمشاريع المصدرية

تعتمد الترجمة الروسية على محرك وقواميس مشاريع [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735) و[antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985) و[antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9). استُخدم مشروع [Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) مصدراً لقائمة السلاسل النصية وأفكار التوطين. أُعدّت مسودات بعض النصوص الإضافية محلياً باستخدام نموذج [Argos Translate](https://github.com/argosopentech/argospm-index) ثم نُقّحت بتعديلات تحريرية.

توجد نصوص تراخيص المشاريع المصدرية في مجلد `localization/upstream`.
