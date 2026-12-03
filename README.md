<div align="center">

<h1>🍎 ИСПОЛЬЗУЕТЕ macOS?</h1>

<p>Для пользователей <strong>MacBook, iMac, Mac mini, Mac Studio</strong> и других компьютеров Apple рекомендуем попробовать сторонний патчер:</p>

<p><strong>Open Antigravity Patcher by AvenCores</strong></p>

<p>
  <a href="https://sourceforge.net/projects/open-antigravity-patcher/files/">
    <img src="https://img.shields.io/badge/%D0%A1%D0%BA%D0%B0%D1%87%D0%B0%D1%82%D1%8C_%D0%B0%D0%BA%D1%82%D1%83%D0%B0%D0%BB%D1%8C%D0%BD%D1%83%D1%8E_%D0%B2%D0%B5%D1%80%D1%81%D0%B8%D1%8E-SourceForge-0071E3?style=for-the-badge&logo=apple&logoColor=white" alt="Скачать актуальную версию — Open Antigravity Patcher by AvenCores (SourceForge)" height="48">
  </a>
</p>

<p>
  <sub>
    Прямая ссылка на скачивание (SourceForge): <a href="https://sourceforge.net/projects/open-antigravity-patcher/files/">sourceforge.net/projects/open-antigravity-patcher/files/</a><br>
    <em>Оригинальная страница автора AvenCores на GitHub сейчас недоступна (HTTP 404), поэтому основная кнопка ведёт на проверенную страницу SourceForge.</em>
  </sub>
</p>

</div>

<sub><strong>Не получилось? Попробуйте альтернативные патчеры:</strong></sub>

- <sub><strong>RendeRR</strong> — https://github.com/RendeRR/antigravity-patcher</sub>
- <sub><strong>QNIX-Dev</strong> — https://github.com/QNIX-Dev/eligibility-antigravity-patcher</sub>
- <sub><strong>pdnczone</strong> — https://github.com/pdnczone/open-antigravity-patcher</sub>
- <sub><strong>cu-e</strong> — https://github.com/cu-e/antigravity-region-fix</sub>
- <sub><strong>ag-repatch</strong> — https://github.com/etosheartem/ag-repatch</sub>

<sub><em>Это независимые сторонние проекты, совместимость которых с конкретной версией Antigravity необходимо проверять отдельно.</em></sub>

<hr>

# Русификатор и патч Antigravity

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

Комплект только для **Antigravity App 2.37.0** на **Windows 10 и Windows 11 x64 (AMD64)**. Можно установить региональный патч отдельно (`Patch`) или вместе с русским переводом интерфейса (`Patch-RU`). Установщик оформлен в стиле **iOS 27 Liquid Glass** (кристально прозрачное стекло на OLED-фоне с планетой), автоматически определяет путь к Antigravity при запуске (а если не находит — предлагает выбрать папку вручную), поддерживает повторную установку, смену варианта (`Patch` ↔ `Patch-RU`) и полный откат.

> **Для пользователей из неподдерживаемых стран:** обычно требуется работающий VPN. В официальном списке Antigravity отсутствуют Россия, Беларусь, материковый Китай, Иран, Сирия, Афганистан, КНДР, Мьянма и Куба. Google учитывает страну аккаунта и местоположение. Успешная работа аккаунта и ответа моделей зависит от проверки Google. [Список Google](https://antigravity.google/docs/faq).

## Спонсор

🌐 VPN для Gemini, NotebookLM и Antigravity. Сервис предлагает белые списки, множество серверов и может использоваться для смены региона Epic Games Store. Работоспособность VPN с Antigravity и вышеуказанными сервисами проверена и гарантированно работает.

- [Открыть Telegram-бота](https://t.me/Geodema_bot?start=p_aa8d022b)
- [Открыть сайт VPN](https://magnit.help/paa8d022b)

## Какой файл скачать

В каждом релизе в разделе **Assets** доступны ровно два архива для **Windows 10 / 11 x64**:

| Система | Только региональный патч | Патч и русский язык |
| --- | --- | --- |
| Windows 11 / 10 (x86-64 / AMD64) | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |

Дополнительных зависимостей не требуется — всё необходимое уже включено в архив.

## Установка

1. Откройте [страницу релизов](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest).
2. Скачайте архив **только с патчем** (`Patch`) или **патч с русификатором** (`Patch-RU`).
3. Закройте Antigravity.
4. **Полностью распакуйте ZIP-архив** в отдельную папку (правой кнопкой на ZIP → **«Извлечь всё»**, не запускайте файлы прямо из архива).
5. Откройте распакованную папку и запустите **УСТАНОВИТЬ.vbs**. Установщик автоматически найдёт папку Antigravity; если папка не найдена, появится меню с предложением выбрать её вручную (либо используйте кнопку **«Выбрать…»**). Нажмите **«УСТАНОВИТЬ»**.
6. После сообщения об успехе запустите Antigravity.

Google не относит Россию и Беларусь к поддерживаемым странам. VPN и патч не являются официальным способом доступа, а доступ к моделям зависит от проверки аккаунта и сервиса Google. [Справка Antigravity](https://antigravity.google/docs/faq).

## Вернуть оригинал

Закройте Antigravity, снова запустите **УСТАНОВИТЬ.vbs** из распакованной папки и нажмите **«ВОССТАНОВИТЬ»**. Для отката используются полные резервные копии исходных файлов, созданные при установке.

## Совместимость и проверка

- Поддерживается **Antigravity App 2.37.0** только на **Windows 10 и Windows 11 x64 (AMD64)**. Другая версия может содержать другие файлы — установщик сверяет версию и контрольные суммы и останавливается при несовпадении. После обновления Antigravity потребуется выпуск комплекта для новой версии.
- На **Windows 11 / 10 x64** проверены: автоматическое определение пути к Antigravity и показ меню ручного выбора при отсутствии установки, реальная установка обоих вариантов (`Patch` и `Patch-RU`), повторная установка, смена варианта, откат, блокировка при отсутствии прав записи, кликабельность кнопок, визуальный интерфейс, а также перевод интерфейса, включая **подсказки о группах моделей и лимитах квот**.
- Тексты сторонних сайтов, произвольных плагинов и сообщения сервера могут остаться на английском.
- Работоспособность входа и доступа к моделям зависит от аккаунта и сервиса Google. Сам факт применения патча не подтверждает доступ к сервису.

## Как это работает

Региональный патч заменяет 23 вхождения строки `ineligible` в локальном `language_server.exe` на строку той же длины. Среди них есть строки, связанные с квотами и тарифами, поэтому возможное влияние на эти функции полностью не изучено. Установщик сверяет версию, исходную контрольную сумму и результат, а оригинальный файл сохраняет для отката.

В сборке с переводом (`Patch-RU`) локализатор добавляет словарь и движок перевода в `app.asar` установленной программы (включая перевод диалогов, квот и подсказок о группах моделей). Оригинал сохраняется для восстановления. Данные ваших проектов и диалогов при этом не редактируются.

## Благодарности и исходные проекты

В русификаторе использованы движок и словари проектов [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735), [antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985) и [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9). [Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) использовался как источник списка строк и идей локализации. Черновики части дополнительных строк были созданы локально с помощью модели [Argos Translate](https://github.com/argosopentech/argospm-index) и дополнены редакторскими правками.

Тексты лицензий исходных проектов находятся в папке `localization/upstream`.
