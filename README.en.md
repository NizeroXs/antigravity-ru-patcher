<div align="center">

<h1>🍎 USING macOS?</h1>

<p>For users on <strong>MacBook, iMac, Mac mini, Mac Studio</strong>, and other Apple computers, we recommend trying a third-party patcher:</p>

<p><strong>Open Antigravity Patcher by AvenCores</strong></p>

<p>
  <a href="https://sourceforge.net/projects/open-antigravity-patcher/files/">
    <img src="https://img.shields.io/badge/Download_Latest_Version-SourceForge-0071E3?style=for-the-badge&logo=apple&logoColor=white" alt="Download Latest Version — Open Antigravity Patcher by AvenCores (SourceForge)" height="48">
  </a>
</p>

<p>
  <sub>
    Direct download (SourceForge): <a href="https://sourceforge.net/projects/open-antigravity-patcher/files/">sourceforge.net/projects/open-antigravity-patcher/files/</a><br>
    <em>AvenCores' original GitHub page is currently unavailable (HTTP 404), so the primary button links to the verified SourceForge downloads page.</em>
  </sub>
</p>

</div>

<sub><strong>Didn't work? Try these alternative patchers:</strong></sub>

- <sub><strong>RendeRR</strong> — https://github.com/RendeRR/antigravity-patcher</sub>
- <sub><strong>QNIX-Dev</strong> — https://github.com/QNIX-Dev/eligibility-antigravity-patcher</sub>
- <sub><strong>pdnczone</strong> — https://github.com/pdnczone/open-antigravity-patcher</sub>
- <sub><strong>cu-e</strong> — https://github.com/cu-e/antigravity-region-fix</sub>
- <sub><strong>ag-repatch</strong> — https://github.com/etosheartem/ag-repatch</sub>

<sub><em>These are independent third-party projects; their compatibility with a specific Antigravity version must be verified separately.</em></sub>

<hr>

# Antigravity Russian translation and regional patch

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

This kit targets **Antigravity App 2.37.0** exclusively on **Windows 10 and Windows 11 x64 (AMD64)**. You can install the regional patch alone (`Patch`) or together with the Russian interface translation (`Patch-RU`). The installer features a crystal-clear **iOS 27 Liquid Glass** UI over an OLED planet backdrop, automatically detects the Antigravity path at launch (and displays a prompt to choose the folder manually if not found), and supports repeat installation, variant switching (`Patch` ↔ `Patch-RU`), and full rollback.

> **For users in unsupported countries:** a working VPN is usually required. Google's official Antigravity list does not include Russia, Belarus, mainland China, Iran, Syria, Afghanistan, North Korea, Myanmar, or Cuba. Google checks both account country and location. Successful account operation and model responses depend on Google's checks. [Google's list](https://antigravity.google/docs/faq).

## Sponsor

🌐 VPN for Gemini, NotebookLM and Antigravity. The service offers allowlists, multiple servers, and support for changing the Epic Games Store region. Its operation with Antigravity and the services listed above has been verified and is guaranteed to work.

- [Open the Telegram bot](https://t.me/Geodema_bot?start=p_aa8d022b)
- [Open the VPN website](https://magnit.help/paa8d022b)

## Which file to download

Each release includes **exactly two** archives in **Assets** for **Windows 10 / 11 x64**:

| System | Regional patch only | Patch and Russian language |
| --- | --- | --- |
| Windows 11 / 10 (x86-64 / AMD64) | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |

No additional dependencies are required—everything needed is bundled in the archive.

## Installation

1. Open the [releases page](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest).
2. Download the **patch-only** archive (`Patch`) or the **patch with Russian translation** archive (`Patch-RU`).
3. Close Antigravity.
4. **Fully extract the ZIP archive** into a separate folder (right-click the ZIP → **Extract All**; do not run files directly from inside the archive).
5. Open the extracted folder and launch **УСТАНОВИТЬ.vbs**. The installer automatically locates Antigravity; if it is not found, a menu appears prompting you to select the folder manually (or click **Выбрать…**). Then click **УСТАНОВИТЬ**.
6. Once the success message appears, start Antigravity.

Google does not list Russia or Belarus as supported countries. VPN and this patch are not an official access method, and access to models depends on Google's account and service checks. [Antigravity FAQ](https://antigravity.google/docs/faq).

## Restore the original files

Close Antigravity, launch **УСТАНОВИТЬ.vbs** again from the extracted folder, and click **ВОССТАНОВИТЬ**. Full backups of the original files created during installation are used for rollback.

## Compatibility and verification

- Supports **Antigravity App 2.37.0** exclusively on **Windows 10 and Windows 11 x64 (AMD64)**. Other versions may contain different files—the installer verifies the version and checksums and stops on any mismatch. After an Antigravity update, a kit for the new version will be required.
- Verified on **Windows 11 / 10 x64**: automatic Antigravity path detection and the manual folder-selection prompt when not found, real installations of both variants (`Patch` and `Patch-RU`), repeat installation, variant switching, rollback, write-permission blocking, clickable Liquid Glass buttons, and interface translation including **tooltips/hints for model groups and quota limits**.
- External websites, arbitrary plugins, and server messages may remain in English.
- Login and model access depend on your Google account and Google's service. Applying the patch alone does not guarantee service access.

## How it works

The regional patch replaces 23 occurrences of `ineligible` in the local `language_server.exe` with an equal-length string. Some occurrences are related to quotas and plans, so possible effects on these features have not been fully studied. The installer verifies the version, original checksum, and result, and keeps the original file for rollback.

In the translation build (`Patch-RU`), the localizer adds a dictionary and translation engine to the installed application's `app.asar` (including translation of dialogs, quotas, and model group quota tooltips/hints). The original is preserved for restoration. Your project and conversation data are not modified.

## Credits and upstream projects

The Russian localization uses the engine and dictionaries from [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735), [antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985), and [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9). [Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) was used as a source of string lists and localization ideas. Drafts for some additional strings were generated locally using an [Argos Translate](https://github.com/argosopentech/argospm-index) model and refined with editorial edits.

Upstream license texts are stored in `localization/upstream`.
