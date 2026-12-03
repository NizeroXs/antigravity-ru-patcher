# Parche regional y traducción al ruso de Antigravity

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

Este paquete es compatible con **Antigravity App 2.37.0** en **Windows 10 y 11 x64**, **Linux x64 / ARM64** y una variante experimental para **macOS Intel / Apple Silicon**. Puedes instalar solo el parche regional (`Patch`) o junto con la traducción al ruso de la interfaz (`Patch-RU`). Los instaladores tienen diseño iOS 27 Liquid Glass y admiten reinstalación, cambio de variante (`Patch` ↔ `Patch-RU`) y reversión completa.

> **Para usuarios en países no admitidos:** normalmente se necesita una VPN funcional. En la lista oficial de Antigravity no figuran Rusia, Bielorrusia, China continental, Irán, Siria, Afganistán, Corea del Norte, Myanmar ni Cuba. Google verifica el país de la cuenta y la ubicación; el funcionamiento de la cuenta y las respuestas de los modelos dependen de la comprobación de Google. [Lista de Google](https://antigravity.google/docs/faq).

## Patrocinador

🌐 VPN para Gemini, NotebookLM y Antigravity. El servicio ofrece listas blancas (allowlists), múltiples servidores y soporte para cambiar la región de Epic Games Store. Su funcionamiento con Antigravity y los servicios mencionados ha sido verificado y está garantizado.

- [Abrir el bot de Telegram](https://t.me/Geodema_bot?start=p_aa8d022b)
- [Abrir el sitio de la VPN](https://magnit.help/paa8d022b)

## Qué archivo descargar

En **Assets** de la página de versiones, elige el archivo correspondiente a tu sistema:

| Sistema | Solo parche regional | Parche e idioma ruso |
| --- | --- | --- |
| Windows 10/11, x64 | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |
| Linux, x64 | `Antigravity-Patch-2.37.0-Linux-x64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-x64.zip` |
| Linux, ARM64 | `Antigravity-Patch-2.37.0-Linux-arm64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-arm64.zip` |
| macOS, Intel | `Antigravity-Patch-2.37.0-macOS-x64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-x64-EXPERIMENTAL.zip` |
| macOS, Apple Silicon | `Antigravity-Patch-2.37.0-macOS-arm64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-arm64-EXPERIMENTAL.zip` |

En **Windows** no se requieren dependencias adicionales. En **Linux** se necesitan Python 3 y Tkinter (`python3-tk`). En **macOS** **ya no se requiere Python 3** (usa JXA y WebKit `WKWebView` nativos), aunque sigue siendo experimental: sustituye la firma de Google por una firma ad-hoc local y debilita la validación de bibliotecas tras tu confirmación. Todos los botones del instalador están en ruso: **УСТАНОВИТЬ**, **ВОССТАНОВИТЬ** y **Выбрать…**.

## Instalación

1. Abre la [página de versiones](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest).
2. Descarga el archivo de **solo parche** (`Patch`) o **parche con traducción al ruso** (`Patch-RU`).
3. Cierra Antigravity (en macOS, sal por completo con `Cmd+Q`).
4. **Extrae todo el ZIP** en una carpeta separada:
   - **Windows:** clic derecho en el ZIP → **Extraer todo**.
   - **Linux:** extrae el archivo y, si hace falta, da permisos de ejecución (`chmod +x УСТАНОВИТЬ.sh`).
   - **macOS:** si Gatekeeper bloquea `УСТАНОВИТЬ.command`, haz clic derecho → **Abrir** (o ejecuta `xattr -dr com.apple.quarantine .` en la carpeta extraída).
5. Ejecuta **УСТАНОВИТЬ.vbs** (Windows), **УСТАНОВИТЬ.sh** (Linux) o **УСТАНОВИТЬ.command** (macOS). Si es necesario, selecciona la carpeta o `Antigravity.app` con **Выбрать…** y pulsa **УСТАНОВИТЬ** (en macOS confirma también el aviso de firma).
6. Cuando aparezca el mensaje de éxito, inicia Antigravity.

Google no incluye a Rusia, Bielorrusia ni Cuba entre los países admitidos. La VPN y este parche no son métodos oficiales y el acceso depende de las comprobaciones de cuenta y servicio de Google. [Preguntas frecuentes de Antigravity](https://antigravity.google/docs/faq).

## Restaurar los archivos originales

Cierra Antigravity, vuelve a abrir el instalador desde la carpeta extraída y pulsa **ВОССТАНОВИТЬ**. Se usan copias de seguridad completas creadas al instalar (en macOS restauran también la firma original de Google y la notarización Developer ID).

## Compatibilidad y verificación

- Compatible con **Antigravity App 2.37.0** (comprueba versión y sumas de verificación; tras actualizar Antigravity hará falta una nueva versión del paquete).
- **Windows 10 y 11 x64:** verificado con instalaciones reales de ambas variantes, reinstalación, cambio de variante, restauración, bloqueo sin permisos de escritura y traducción completa de la interfaz, incluidos **diálogos, cuotas y avisos/sugerencias sobre grupos de modelos y límites de cuotas**.
- **Linux x64 y ARM64:** requiere `python3` + `python3-tk`, escritorio gráfico y permisos de escritura (con `sudo` para directorios del sistema; las copias se guardan en `~/.local/share/antigravity-ru-patcher` del usuario). Instalación, reinstalación, cambio entre variantes/reversión y UI Liquid Glass verificados en GitHub Actions sobre `ubuntu-24.04` (x64) y `ubuntu-24.04-arm` (ARM64) bajo `Xvfb`.
- **macOS Intel y Apple Silicon (experimental):** **no requiere Python 3**. Si `/Applications` es de solo lectura, mueve `Antigravity.app` a `~/Applications`. Verificado en GitHub Actions (`macos-15` Apple Silicon y `macos-15-intel` x64): instalación, reinstalación, cambio de variante, reversión con restauración exacta de la firma de Google (`codesign --verify --deep --strict` y `spctl --assess` `Notarized Developer ID`), arranque de `WKWebView`, ejecución de 20 s de `Antigravity` + `language_server`, registro de `antigravity://` y Keychain aislado. Debido al cambio de firma (`cdhash`), Keychain puede volver a pedir permiso; el inicio de sesión interactivo humano con Google OAuth en macOS no fue probado. Detalles en [macos/README.md](macos/README.md).
- El parche sustituye 23 apariciones de `ineligible` en `language_server` por una cadena de igual longitud; `Patch-RU` añade el diccionario y motor de traducción a `app.asar` (incluidos diálogos, cuotas y sugerencias de grupos de modelos). Sitios externos, complementos de terceros y mensajes del servidor pueden seguir en inglés.

## Créditos

Consulta la [página rusa](README.md#благодарности-и-исходные-проекты) para conocer los proyectos de origen, autores y licencias. Los textos de las licencias están en `localization/upstream`.
