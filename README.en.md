# Antigravity Russian translation and regional patch

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

This kit supports **Antigravity App 2.37.0** on **Windows 10 and 11 x64**, **Linux x64 / ARM64**, and an experimental build for **macOS Intel / Apple Silicon**. You can install the regional patch alone (`Patch`) or together with the Russian interface translation (`Patch-RU`). The installers feature an iOS 27 Liquid Glass UI and support repeat installation, variant switching (`Patch` ↔ `Patch-RU`), and full rollback.

> **For users in unsupported countries:** a working VPN is usually required. Google's official Antigravity list does not include Russia, Belarus, mainland China, Iran, Syria, Afghanistan, North Korea, Myanmar, or Cuba. Google checks both account country and location. Successful account operation and model responses depend on Google's checks. [Google's list](https://antigravity.google/docs/faq).

## Sponsor

🌐 VPN for Gemini, NotebookLM and Antigravity. The service offers allowlists, multiple servers, and support for changing the Epic Games Store region. Its operation with Antigravity and the services listed above has been verified and is guaranteed to work.

- [Open the Telegram bot](https://t.me/Geodema_bot?start=p_aa8d022b)
- [Open the VPN website](https://magnit.help/paa8d022b)

## Which file to download

Under **Assets** on the release page, choose the archive for your system.

| System | Regional patch only | Patch and Russian language |
| --- | --- | --- |
| Windows 10/11, x64 | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |
| Linux, x64 | `Antigravity-Patch-2.37.0-Linux-x64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-x64.zip` |
| Linux, ARM64 | `Antigravity-Patch-2.37.0-Linux-arm64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-arm64.zip` |
| macOS, Intel | `Antigravity-Patch-2.37.0-macOS-x64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-x64-EXPERIMENTAL.zip` |
| macOS, Apple Silicon | `Antigravity-Patch-2.37.0-macOS-arm64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-arm64-EXPERIMENTAL.zip` |

On **Windows**, no additional dependencies are required. On **Linux**, Python 3 and Tkinter (`python3-tk`) are required. On **macOS**, **Python 3 is no longer required** (built-in JXA and WebKit `WKWebView` are used), though the installer remains experimental: it replaces Google's signature with a local ad-hoc signature and, after your confirmation, weakens library validation for loaded libraries. All installer buttons are unified across platforms (**УСТАНОВИТЬ**, **ВОССТАНОВИТЬ**, **Выбрать…**) and are in Russian.

## Installation

1. Open the [releases page](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest).
2. Download the **patch-only** archive (`Patch`) or the **patch with Russian translation** archive (`Patch-RU`).
3. Close Antigravity (on macOS, quit completely via `Cmd+Q`).
4. **Fully extract the ZIP archive** into a separate folder (do not run files directly from inside the archive).
   - **Windows:** right-click the ZIP → **Extract All**.
   - **Linux:** extract the archive and, if needed, make `УСТАНОВИТЬ.sh` executable (`chmod +x УСТАНОВИТЬ.sh` or via file properties).
   - **macOS:** if Gatekeeper blocks `УСТАНОВИТЬ.command`, right-click → **Open** (or run `xattr -dr com.apple.quarantine .` inside the extracted folder).
5. Open the extracted folder and launch **УСТАНОВИТЬ.vbs** on Windows, **УСТАНОВИТЬ.sh** on Linux, or **УСТАНОВИТЬ.command** on macOS. If needed, select the installation folder (or `Antigravity.app`) using **Выбрать…** and click **УСТАНОВИТЬ** (on macOS, also confirm the signature modification prompt).
6. Once the success message appears, start Antigravity.

Google does not list Russia or Belarus as supported countries. VPN and this patch are not an official access method, and access to models depends on Google's account and service checks. [Antigravity FAQ](https://antigravity.google/docs/faq).

## Restore the original files

Close Antigravity, reopen the installer from the extracted folder, and click **ВОССТАНОВИТЬ**. Full backups created during installation are used for rollback (on macOS, including the original Google signature and Developer ID notarization).

## Compatibility and verification

- Supports **Antigravity App 2.37.0**. Other versions may contain different files—the installer verifies the version and checksums and stops on any mismatch. After an Antigravity update, a kit for the new version will be required.
- **Windows 10 and 11 x64:** verified with real installations of both variants (`Patch` and `Patch-RU`), repeat installation, variant switching, rollback, write-permission blocking, the visual UI, and interface translation including **tooltips/hints for model groups and quota limits**.
- **Linux x64 and ARM64:** requires `python3` with `python3-tk`, a graphical desktop (X11/Wayland), and write access to the program directory (if installed in a system directory, run with `sudo`; backups are saved to the invoking user's home directory `~/.local/share/antigravity-ru-patcher`). Installation, repeat installation, cross-variant switching/rollback, and the Liquid Glass GUI launch were verified in GitHub Actions on `ubuntu-24.04` (x64) and `ubuntu-24.04-arm` (ARM64) under `Xvfb`.
- **macOS Intel and Apple Silicon — experimental:** **Python 3 is not required**. The installer checks write access (if `/Applications` is read-only, move `Antigravity.app` to `~/Applications`), saves a full `.app` copy to `~/Library/Application Support/Antigravity-Patcher/Backups/2.37.0/`, automatically removes quarantine from the bundled `runtime/node`, replaces Google's signature with a local ad-hoc signature, and adds `com.apple.security.cs.disable-library-validation`. Verified in GitHub Actions (`macos-15` Apple Silicon and `macos-15-intel` x64): both installation variants, repeat installation, cross-variant switching, full rollback with exact Google signature restoration (`codesign --verify --deep --strict` and `spctl --assess` `Notarized Developer ID`), `WKWebView` GUI launch, 20-second startup of `Antigravity` + `language_server` without crashes, `antigravity://` URL scheme registration, and isolated `Keychain` operation. Due to the signature change (`cdhash`), existing Keychain items (`Antigravity Safe Storage`) may re-prompt for permission, and interactive human Google OAuth login on macOS was not tested. See [macos/README.md](macos/README.md) for details.
- External websites, arbitrary plugins, and server messages may remain in English.
- Login and model access depend on your Google account and Google's service. Applying the patch alone does not guarantee service access.

## How it works

The regional patch replaces 23 occurrences of `ineligible` in the local `language_server` with an equal-length string. Some occurrences are related to quotas and plans, so possible effects on these features have not been fully studied. The installer verifies the version, original checksum, and result, and keeps the original file for rollback.

In the translation build (`Patch-RU`), the localizer adds a dictionary and translation engine to the installed application's `app.asar` (including translation of dialogs, quotas, and model group quota tooltips/hints). The original is preserved for restoration. Your project and conversation data are not modified.

## Credits and upstream projects

The Russian localization uses the engine and dictionaries from [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735), [antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985), and [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9). [Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) was used as a source of string lists and localization ideas. Drafts for some additional strings were generated locally using an [Argos Translate](https://github.com/argosopentech/argospm-index) model and refined with editorial edits.

Upstream license texts are stored in `localization/upstream`.
