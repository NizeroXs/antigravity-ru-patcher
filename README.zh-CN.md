# Antigravity 地区补丁和俄语界面翻译

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

本项目适用于 **Antigravity App 2.37.0**（**Windows 10/11 x64**、**Linux x64 / ARM64** 及 **macOS Intel / Apple Silicon** 实验版）。您可以单独安装地区补丁（`Patch`），也可以同时安装地区补丁与俄语界面翻译（`Patch-RU`）。安装程序采用 iOS 27 Liquid Glass 界面风格，支持重复安装、版本切换（`Patch` ↔ `Patch-RU`）和完整回滚。

> **致未受支持地区的用户：** 通常需要可用的 VPN。Google 官方 Antigravity 支持列表目前不包含中国大陆、俄罗斯、白俄罗斯、伊朗、叙利亚、阿富汗、朝鲜、缅甸和古巴（香港、澳门和台湾在列表中单独列出）。Google 会检查账号归属国家/地区和当前位置，账号及模型响应是否可用取决于 Google 的审核。[Google 支持列表](https://antigravity.google/docs/faq)。

## 赞助商

🌐 面向 Gemini、NotebookLM 和 Antigravity 的 VPN。该服务提供白名单、多个服务器节点，并支持更改 Epic Games Store 地区。其与 Antigravity 及上述服务的兼容性已经过验证，保证可用。

- [打开 Telegram 机器人](https://t.me/Geodema_bot?start=p_aa8d022b)
- [打开 VPN 网站](https://magnit.help/paa8d022b)

## 下载文件说明

在发布页面的 **Assets** 中选择对应系统的压缩包：

| 系统 | 仅地区补丁 | 补丁与俄语界面 |
| --- | --- | --- |
| Windows 10/11, x64 | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |
| Linux, x64 | `Antigravity-Patch-2.37.0-Linux-x64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-x64.zip` |
| Linux, ARM64 | `Antigravity-Patch-2.37.0-Linux-arm64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-arm64.zip` |
| macOS, Intel | `Antigravity-Patch-2.37.0-macOS-x64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-x64-EXPERIMENTAL.zip` |
| macOS, Apple Silicon | `Antigravity-Patch-2.37.0-macOS-arm64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-arm64-EXPERIMENTAL.zip` |

**Windows** 无需额外依赖；**Linux** 需要 `python3` 和 `python3-tk`；**macOS** **不再需要 Python 3**（使用系统内置的 JXA 与 WebKit `WKWebView`），但仍属于实验版本，会用本地 ad-hoc 签名替换 Google 签名，并在您确认后放宽库加载验证。所有平台的安装程序按钮均为俄语：**УСТАНОВИТЬ**（安装）、**ВОССТАНОВИТЬ**（恢复）、**Выбрать…**（选择）。

## 安装步骤

1. 打开 [发布页面](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest)。
2. 下载**仅地区补丁**（`Patch`）或**补丁与俄语翻译**（`Patch-RU`）压缩包。
3. 关闭 Antigravity（在 macOS 上请通过 `Cmd+Q` 完全退出）。
4. **完整解压 ZIP 压缩包**到独立文件夹（不要直接在压缩包内运行）：
   - **Windows：** 右键 ZIP → **全部解压缩**。
   - **Linux：** 解压后如有需要请赋予执行权限（`chmod +x УСТАНОВИТЬ.sh`）。
   - **macOS：** 若 Gatekeeper 拦截 `УСТАНОВИТЬ.command`，请右键 → **打开**（或在解压目录执行 `xattr -dr com.apple.quarantine .`）。
5. 运行 **УСТАНОВИТЬ.vbs**（Windows）、**УСТАНОВИТЬ.sh**（Linux）或 **УСТАНОВИТЬ.command**（macOS）。如有需要可使用 **Выбрать…** 选择目录或 `Antigravity.app`，点击 **УСТАНОВИТЬ**（macOS 需确认签名修改提示）。
6. 提示成功后启动 Antigravity。

Google 并不支持中国大陆、俄罗斯和白俄罗斯等地区。VPN 和补丁均非官方访问方式，账号登录与模型访问完全取决于 Google 的账号及服务检查。[Antigravity 官方 FAQ](https://antigravity.google/docs/faq)。

## 恢复原文件

关闭 Antigravity，重新打开解压目录中的安装程序并点击 **ВОССТАНОВИТЬ**。程序会使用安装时创建的完整备份进行回滚（macOS 上会恢复原始 Google 签名和 Developer ID 公证状态）。

## 兼容性与测试情况

- 仅支持 **Antigravity App 2.37.0**（会校验版本与哈希值，不匹配时安全中止；软件更新后需等待对应新版补丁）。
- **Windows 10/11 x64：** 已实际验证两种版本安装、重复安装、版本切换、回滚、无写入权限拦截及俄语翻译（含界面、对话框、配额和**模型组配额提示信息**）。
- **Linux x64 / ARM64：** 需 `python3` + `python3-tk`、图形桌面及写入权限（系统目录可通过 `sudo` 运行，备份保存在当前用户的 `~/.local/share/antigravity-ru-patcher`）。已在 GitHub Actions 的 `ubuntu-24.04`（x64）和 `ubuntu-24.04-arm`（ARM64）`Xvfb` 环境下验证安装、重复安装、跨版本切换/回滚及 Liquid Glass 界面。
- **macOS Intel / Apple Silicon（实验版）：** **无需 Python 3**。若 `/Applications` 为只读，请将 `Antigravity.app` 移至 `~/Applications`。已在 GitHub Actions（`macos-15` Apple Silicon 和 `macos-15-intel` x64）中验证：安装、重复安装、跨版本切换、回滚并恢复 Google 签名（`codesign --verify --deep --strict` 与 `spctl --assess` `Notarized Developer ID`）、`WKWebView` 界面启动、`Antigravity` 与 `language_server` 连续运行 20 秒无崩溃、`antigravity://` 注册及独立 Keychain。因 ad-hoc 签名改变了 `cdhash`，现有 Keychain 条目可能会重新请求授权；macOS 上的人工交互式 Google OAuth 登录尚未测试。详情见 [macos/README.md](macos/README.md)。

## 工作原理

地区补丁会替换本地 `language_server` 中 23 处 `ineligible` 为等长字符串（部分涉及配额和套餐，相关影响尚未完全明确），并在修改前保存备份。`Patch-RU` 会将词典和翻译引擎注入 `app.asar`（涵盖界面、对话框、配额及模型组配额提示），不修改您的项目或对话数据。外部网站、第三方插件和服务端消息可能仍显示英文。

## 致谢

俄语本地化使用了 [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735)、[antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985) 和 [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9) 的引擎与词典。[Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) 提供了源字符串及本地化思路。部分补充文本最初使用 [Argos Translate](https://github.com/argosopentech/argospm-index) 在本地生成草稿，之后进行了编辑。上游许可证位于 `localization/upstream`。
