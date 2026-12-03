# Antigravity Russian translation and regional patch

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

This kit supports **Antigravity App 2.37.0 on Windows 10 and 11 x64, with experimental Linux x64 / ARM64 and macOS Intel / Apple Silicon packages**. Choose the regional patch alone or the patch together with the Russian interface translation.

> **For users in unsupported regions:** a working VPN is usually needed. Google does not list Russia, Belarus, mainland China, Iran, Syria, Afghanistan, North Korea, Myanmar or Cuba as supported. Google considers both account association and location. The patch and VPN have not been verified to work in every region. [Google’s list](https://antigravity.google/docs/faq).

## Sponsor

🌐 VPN for Gemini, NotebookLM and Antigravity. The advertiser states that the service offers allowlists, multiple servers and support for changing the Epic Games Store region. We have not independently verified these claims.

- [Open the Telegram bot](https://t.me/Geodema_bot?start=p_aa8d022b)
- [Open the VPN website](https://magnit.help/paa8d022b)

## Installation

1. Open the [releases page](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest).
2. Download the **patch-only** archive or the **patch and Russian translation** archive.
3. Close Antigravity.
4. Right-click the ZIP file and select **Extract All**.
5. Open the extracted folder, run **УСТАНОВИТЬ** and click the install button.
6. Once installation succeeds, start Antigravity.

Google does not list Russia or Belarus as supported countries. VPN and this patch are not officially supported access methods, and Google controls service eligibility. [Antigravity FAQ](https://antigravity.google/docs/faq).

## Restore the original files

Close Antigravity, reopen the installer from the extracted folder and click **ВОССТАНОВИТЬ**. The installer uses the backups created during installation.

## Compatibility

- Supports **Antigravity App 2.37.0 for Windows x64**. The installer checks the version and file hashes and reports mismatches.
- An Antigravity update requires a kit prepared for the new version.
- **Linux x64 and ARM64 is experimental.** Python 3 with Tkinter, a graphical desktop and write access to the application directory are required. Extract the ZIP, allow `УСТАНОВИТЬ.sh` to execute in file properties and launch it.
- **macOS Intel and Apple Silicon is experimental.** Python 3 and write access to the application folder are required. The installer backs up the app, replaces Google’s signature with an ad-hoc signature, and asks for consent to weaken Library Validation. Signing and restore are checked on an isolated GitHub Actions copy. App startup, account access and Keychain after signing have not been verified. See [macOS notes](macos/README.md).
- External websites, arbitrary plugins and server messages may remain in English.
- Account eligibility and service access depend on Google. Applying the patch alone does not establish that the service will accept the account.

## How it works

The regional patch replaces 23 occurrences of `ineligible` in the local `language_server` with an equal-length string. Some matches are associated with quotas and plans, and the possible effects on these features have not been fully studied. The installer checks the version, original and patched hashes, and keeps an original backup for restoration.

The combined package adds a dictionary and translation code to the installed application's `app.asar`, with an original backup for restoration. It does not edit your projects or conversations.

## Credits

The translation uses the engine and dictionaries from [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735), [antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985), and [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9). [Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) supplied a source string list and localization ideas. Some supplemental strings were initially drafted locally using an [Argos Translate](https://github.com/argosopentech/argospm-index) model and subsequently supplemented with editorial revisions.

Upstream license texts are in `localization/upstream`.
