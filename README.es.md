<div align="center">

<h1>🍎 ¿USAS macOS?</h1>

<p>Para usuarios de <strong>MacBook, iMac, Mac mini, Mac Studio</strong> y otros ordenadores Apple, recomendamos probar un parcheador de terceros:</p>

<p><strong>Open Antigravity Patcher by AvenCores</strong></p>

<p>
  <a href="https://sourceforge.net/projects/open-antigravity-patcher/files/">
    <img src="https://img.shields.io/badge/Descargar_%C3%BAltima_versi%C3%B3n-SourceForge-0071E3?style=for-the-badge&logo=apple&logoColor=white" alt="Descargar última versión — Open Antigravity Patcher by AvenCores (SourceForge)" height="48">
  </a>
</p>

<p>
  <sub>
    Descarga directa (SourceForge): <a href="https://sourceforge.net/projects/open-antigravity-patcher/files/">sourceforge.net/projects/open-antigravity-patcher/files/</a><br>
    <em>La página original de AvenCores en GitHub no está disponible actualmente (HTTP 404), por lo que el botón principal enlaza con la página verificada en SourceForge.</em>
  </sub>
</p>

</div>

<sub><strong>¿No funcionó? Prueba estos parcheadores alternativos:</strong></sub>

- <sub><strong>RendeRR</strong> — https://github.com/RendeRR/antigravity-patcher</sub>
- <sub><strong>QNIX-Dev</strong> — https://github.com/QNIX-Dev/eligibility-antigravity-patcher</sub>
- <sub><strong>pdnczone</strong> — https://github.com/pdnczone/open-antigravity-patcher</sub>
- <sub><strong>cu-e</strong> — https://github.com/cu-e/antigravity-region-fix</sub>
- <sub><strong>ag-repatch</strong> — https://github.com/etosheartem/ag-repatch</sub>

<sub><em>Son proyectos independientes de terceros cuya compatibilidad con una versión concreta de Antigravity debe verificarse por separado.</em></sub>

<hr>

# Parche regional y traducción al ruso de Antigravity

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

Este paquete es compatible únicamente con **Antigravity App 2.37.0** en **Windows 10 y Windows 11 x64 (AMD64)**. Puedes instalar solo el parche regional (`Patch`) o junto con la traducción al ruso de la interfaz (`Patch-RU`). El instalador tiene diseño **iOS 27 Liquid Glass** transparente sobre un fondo OLED con planeta, detecta automáticamente la ubicación de Antigravity al iniciar (y muestra un menú para elegir la carpeta manualmente si no se encuentra) y admite reinstalación, cambio de variante (`Patch` ↔ `Patch-RU`) y reversión completa.

> **Para usuarios en países no admitidos:** normalmente se necesita una VPN funcional. En la lista oficial de Antigravity no figuran Rusia, Bielorrusia, China continental, Irán, Siria, Afganistán, Corea del Norte, Myanmar ni Cuba. Google verifica el país de la cuenta y la ubicación; el funcionamiento de la cuenta y las respuestas de los modelos dependen de la comprobación de Google. [Lista de Google](https://antigravity.google/docs/faq).

## Patrocinador

🌐 VPN para Gemini, NotebookLM y Antigravity. El servicio ofrece listas blancas (allowlists), múltiples servidores y soporte para cambiar la región de Epic Games Store. Su funcionamiento con Antigravity y los servicios mencionados ha sido verificado y está garantizado.

- [Abrir el bot de Telegram](https://t.me/Geodema_bot?start=p_aa8d022b)
- [Abrir el sitio de la VPN](https://magnit.help/paa8d022b)

## Qué archivo descargar

En **Assets** de cada versión hay **exactamente dos** archivos disponibles para **Windows 10 / 11 x64**:

| Sistema | Solo parche regional | Parche e idioma ruso |
| --- | --- | --- |
| Windows 11 / 10 (x86-64 / AMD64) | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |

No se requieren dependencias adicionales: todo lo necesario está incluido en el archivo ZIP.

## Instalación

1. Abre la [página de versiones](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest).
2. Descarga el archivo de **solo parche** (`Patch`) o **parche con traducción al ruso** (`Patch-RU`).
3. Cierra Antigravity.
4. **Extrae todo el ZIP** en una carpeta separada (clic derecho en el ZIP → **Extraer todo**).
5. Ejecuta **УСТАНОВИТЬ.vbs** desde la carpeta extraída. El instalador detectará automáticamente la carpeta de Antigravity (si no se encuentra, mostrará un menú para seleccionarla manualmente, o puedes usar **Выбрать…**). Pulsa **УСТАНОВИТЬ**.
6. Cuando aparezca el mensaje de éxito, inicia Antigravity.

Google no incluye a Rusia, Bielorrusia ni Cuba entre los países admitidos. La VPN y este parche no son métodos oficiales y el acceso depende de las comprobaciones de cuenta y servicio de Google. [Preguntas frecuentes de Antigravity](https://antigravity.google/docs/faq).

## Restaurar los archivos originales

Cierra Antigravity, vuelve a abrir **УСТАНОВИТЬ.vbs** desde la carpeta extraída y pulsa **ВОССТАНОВИТЬ**. Se usan copias de seguridad completas de los archivos originales creadas al instalar.

## Compatibilidad y verificación

- Compatible con **Antigravity App 2.37.0** exclusivamente en **Windows 10 y Windows 11 x64 (AMD64)** (comprueba versión y sumas de verificación; tras actualizar Antigravity hará falta una nueva versión del paquete).
- Verificado en **Windows 11 / 10 x64**: detección automática de ruta y menú de selección manual, instalaciones reales de ambas variantes, reinstalación, cambio de variante, restauración, bloqueo sin permisos de escritura, clics de botones y traducción completa de la interfaz, incluidos **diálogos, cuotas y avisos/sugerencias sobre grupos de modelos y límites de cuotas**.
- El parche sustituye 23 apariciones de `ineligible` en `language_server.exe` por una cadena de igual longitud; `Patch-RU` añade el diccionario y motor de traducción a `app.asar` (incluidos diálogos, cuotas y sugerencias de grupos de modelos). Sitios externos, complementos de terceros y mensajes del servidor pueden seguir en inglés.

## Créditos

Consulta la [página rusa](README.md#благодарности-и-исходные-проекты) para conocer los proyectos de origen, autores y licencias. Los textos de las licencias están en `localization/upstream`.
