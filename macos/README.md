# Экспериментальный установщик для macOS (Intel и Apple Silicon)

Предназначен для **Antigravity App 2.37.0** на **macOS Intel (x64)** и **Apple Silicon (arm64)**. Остаётся в статусе **EXPERIMENTAL**, поскольку при модификации меняется подпись разработчика Google.

## Что изменилось в этой версии

- **Python 3 больше не нужен:** графический интерфейс и логика установки реализованы на встроенном macOS **JXA** (`/usr/bin/osascript -l JavaScript`) и **WebKit** (`WKWebView`) в стиле iOS 27 Liquid Glass, с едиными кнопками **«УСТАНОВИТЬ»**, **«ВОССТАНОВИТЬ»** и **«Выбрать…»**.
- Встроенный `runtime/node` (в архивах `Patch-RU`) автоматически очищается от атрибута `com.apple.quarantine` перед сборкой `app.asar`.

## Подготовка и права

1. Полностью закройте Antigravity через `Cmd+Q`.
2. Распакуйте ZIP-архив целиком.
3. Если Gatekeeper блокирует запуск `УСТАНОВИТЬ.command`, откройте его через **правый клик → «Открыть»**, либо выполните в терминале в папке архива:
   ```sh
   xattr -dr com.apple.quarantine .
   ```
4. Установщик ищет `Antigravity.app` в `/Applications` или `~/Applications` (либо позволяет выбрать `.app` кнопкой **«Выбрать…»**). Папка приложения должна быть доступна для записи текущему пользователю: если `/Applications` защищён, переместите `Antigravity.app` в `~/Applications` через Finder.

## Как работает подпись и откат

- Перед первой установкой исходный `.app` целиком копируется в `~/Library/Application Support/Antigravity-Patcher/Backups/2.37.0/`. Подготовленная копия собирается рядом с приложением во временной папке и заменяет бандл атомарно.
- Патчится `Contents/Resources/bin/language_server` (и при выборе `Patch-RU` пересобирается `Contents/Resources/app.asar`).
- После явного подтверждения в диалоге установщика локально ставятся ad-hoc подпись (`codesign --force --sign -`) и исключение `com.apple.security.cs.disable-library-validation` на главное приложение, чтобы оно могло загружать оригинальные фреймворки Electron. Это ослабляет проверку загружаемых библиотек для данного бандла.
- Поддерживаются повторная установка и смена варианта (`Patch` ↔ `Patch-RU`): пересборка каждый раз выполняется поверх сохранённой нетронутой копии оригинала.
- Кнопка **«ВОССТАНОВИТЬ»** возвращает точную копию оригинального бандла, включая подпись Google (`TeamIdentifier=EQHXZ8M8AV`, `Developer ID Application: Google LLC`). Если бандл был обновлён или изменён сторонней модификацией, установка/откат безопасно останавливаются.

## Что реально проверено на реальных macOS (GitHub Actions)

Автотест [`tests/macos_smoke.py`](../tests/macos_smoke.py) успешно пройден на **Apple Silicon (`macos-15`)** и **Intel (`macos-15-intel`)** поверх оригинальных `Antigravity.dmg` (`2.37.0`):

- **Установка, повтор, смена вариантов и откат:** `Patch`, повтор `Patch`, переход `Patch` → `Patch-RU`, повтор `Patch-RU`, переход `Patch-RU` → `Patch`, проверка блокировки при отсутствии прав на запись и полный откат — всё пройдено.
- **Графический интерфейс `WKWebView`:** окно `macos/gui.js` + `macos/ui.html` (`1320x952` retina canvas) запускается, отрисовывает сцену Liquid Glass и корректно взаимодействует с `core.js`.
- **Запуск приложения и `language_server`:** ad-hoc подписанный `language_server` и модифицированный `Antigravity.app` (главный процесс, Helper-процессы GPU/Utility/Renderer и sidecar `language_server`) отработали 20 секунд без сбоев и без записей в `~/Library/Logs/DiagnosticReports`.
- **URL-схема авторизации и Keychain:** в `Info.plist` сохраняется схема `antigravity://`, `LaunchServices` (`lsregister`) регистрирует `com.google.antigravity` и обработчик `antigravity://`, а изолированный тестовый `login.keychain-db` открывается без сбоев при старте. При этом требование подписи меняется с сертификата Google (`EQHXZ8M8AV`) на локальный `cdhash`, поэтому на реальной системе старые записи `Antigravity Safe Storage` в Keychain или авторизация могут потребовать повторного разрешения.
- **Восстановление подписи Google:** после отката по контрольным суммам бандл полностью совпадает с оригиналом, проходит `codesign --verify --deep --strict`, имеет `TeamIdentifier=EQHXZ8M8AV` и принимается Gatekeeper (`spctl --assess`: `accepted`, `source=Notarized Developer ID`).

**Не проверялось в CI:** интерактивный вход живого пользователя через браузерный OAuth Google-аккаунта на macOS.

Детали раннего исследования — в [RESEARCH.md](RESEARCH.md).
