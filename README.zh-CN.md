# Antigravity 地区补丁和俄语界面翻译

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

本项目适用于 **Antigravity App 2.37.0**。发布页面提供单独的地区补丁，以及同时包含地区补丁和俄语界面翻译的安装包。界面翻译的目标语言是俄语。

> 在未受支持的地区通常需要 VPN。VPN 和此补丁均不能保证访问，也不是 Google 官方支持的访问方式。

安装程序的按钮和提示目前使用俄语。

Google 的 Antigravity 可用地区列表目前没有列出中国大陆、俄罗斯、白俄罗斯、伊朗和叙利亚等地区。香港、澳门和台湾在列表中单独列出。请以 Google 的最新说明和账户关联地区为准。[Antigravity 官方常见问题](https://antigravity.google/docs/faq)

地区补丁会修改本地文件。是否能够登录或获得模型响应仍取决于 Google 的服务及账户资格，本项目不保证访问成功。

## 安装

1. 打开 [发布页面](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest)。
2. 根据操作系统选择对应文件，然后选择**仅地区补丁**或**地区补丁加俄语翻译**。请先阅读该版本的兼容性说明。
3. 关闭 Antigravity。
4. 解压下载的安装包，打开解压后的文件夹。
5. 启动安装程序并选择安装。操作系统可能会要求确认权限。
6. 出现成功提示后，重新打开 Antigravity。

如果安装程序提示版本或文件不匹配，请使用针对该版本准备的安装包。Antigravity 更新后通常需要对应的新版本补丁。

## 恢复原文件

关闭 Antigravity，重新打开安装程序并选择恢复。程序使用安装时保存的原文件；请保留这些备份。

## 工作原理

地区补丁会将本地 `language_server` 中指定的 `ineligible` 字节替换为等长字符串。安装程序会检查版本和文件哈希，并在修改前保存备份。带俄语翻译的安装包还会修改本地 `app.asar`，加入翻译引擎和词典。服务端消息、外部网站和第三方插件可能仍显示英文。

## 赞助商

🌐 面向 Gemini、NotebookLM 和 Antigravity 的 VPN。广告方表示该服务提供白名单和多个服务器，也可用于更改 Epic Games Store 地区。这些说法尚未经过独立验证。

- [打开 Telegram 机器人](https://t.me/Geodema_bot?start=p_aa8d022b)
- [打开 VPN 网站](https://magnit.help/paa8d022b)

## 致谢

俄语本地化使用了 [antigravity-i18n](https://github.com/wadewu-ml/antigravity-i18n/tree/44ff735)、[antigravity-ru](https://github.com/SPIDIKSY/antigravity-ru/tree/ea31985) 和 [antigravity-features-v2](https://github.com/WiseYaroslav28/antigravity-features-v2/tree/0af86c9) 的引擎与词典。[Antigravity Chinese Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization/tree/e66b515) 提供了源字符串及本地化思路。部分补充文本最初使用 [Argos Translate](https://github.com/argosopentech/argospm-index) 在本地生成草稿，之后进行了编辑。上游许可证位于 `localization/upstream`。
