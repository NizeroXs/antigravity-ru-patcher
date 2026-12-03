# Antigravity 지역 패치 및 러시아어 번역

[Русский](README.md) · [English](README.en.md) · [Беларуская](README.be.md) · [简体中文](README.zh-CN.md) · [فارسی](README.fa.md) · [العربية](README.ar.md) · [Español](README.es.md) · [한국어](README.ko.md) · [မြန်မာ](README.my.md) · [پښتو](README.ps.md)

이 패키지는 **Windows 10 및 11 x64**, **Linux x64 / ARM64**, 그리고 **macOS Intel / Apple Silicon(실험적)** 용 **Antigravity App 2.37.0**을 지원합니다. 지역 패치만 설치(`Patch`)하거나 러시아어 UI 번역과 함께 설치(`Patch-RU`)할 수 있습니다. 설치 프로그램은 iOS 27 Liquid Glass 스타일 UI를 적용했으며 재설치, 버전 전환(`Patch` ↔ `Patch-RU`) 및 전체 롤백을 지원합니다.

> **지원되지 않는 국가의 사용자 안내:** 일반적으로 작동하는 VPN이 필요합니다. Google 공식 Antigravity 지원 목록에는 러시아, 벨라루스, 중국 본토, 이란, 시리아, 아프가니스탄, 북한, 미얀마, 쿠바가 포함되어 있지 않습니다(홍콩, 마카오, 대만은 별도 표기). Google은 계정 국가와 위치를 모두 확인하며, 계정 작동 및 모델 응답 여부는 Google의 확인에 달려 있습니다. [Google 지원 목록](https://antigravity.google/docs/faq).

## 후원

🌐 Gemini, NotebookLM 및 Antigravity용 VPN입니다. 이 서비스는 허용 목록(allowlist), 다수의 서버, 그리고 Epic Games Store 지역 변경 지원을 제공합니다. Antigravity 및 위 서비스들과의 작동이 검증되었으며 정상 작동을 보장합니다.

- [Telegram 봇 열기](https://t.me/Geodema_bot?start=p_aa8d022b)
- [VPN 웹사이트 열기](https://magnit.help/paa8d022b)

## 다운로드 파일 선택

릴리스 페이지의 **Assets**에서 운영체제에 맞는 파일을 선택하세요:

| 시스템 | 지역 패치만 | 패치 및 러시아어 번역 |
| --- | --- | --- |
| Windows 10/11, x64 | `Antigravity-Patch-2.37.0-Windows-x64.zip` | `Antigravity-Patch-RU-2.37.0-Windows-x64.zip` |
| Linux, x64 | `Antigravity-Patch-2.37.0-Linux-x64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-x64.zip` |
| Linux, ARM64 | `Antigravity-Patch-2.37.0-Linux-arm64.zip` | `Antigravity-Patch-RU-2.37.0-Linux-arm64.zip` |
| macOS, Intel | `Antigravity-Patch-2.37.0-macOS-x64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-x64-EXPERIMENTAL.zip` |
| macOS, Apple Silicon | `Antigravity-Patch-2.37.0-macOS-arm64-EXPERIMENTAL.zip` | `Antigravity-Patch-RU-2.37.0-macOS-arm64-EXPERIMENTAL.zip` |

**Windows**는 추가 종속성이 필요하지 않습니다. **Linux**는 `python3`과 `python3-tk`가 필요합니다. **macOS**에서는 **더 이상 Python 3가 필요하지 않으며**(내장 JXA 및 WebKit `WKWebView` 사용), Google 서명을 로컬 ad-hoc 서명으로 교체하고 사용자 확인 후 라이브러리 검증을 완화하므로 실험적 상태입니다. 모든 플랫폼에서 설치 프로그램 버튼은 러시아어(**УСТАНОВИТЬ**, **ВОССТАНОВИТЬ**, **Выбрать…**)로 통일되어 있습니다.

## 설치 방법

1. [릴리스 페이지](https://github.com/NizeroXs/antigravity-ru-patcher/releases/latest)를 엽니다.
2. **지역 패치만**(`Patch`) 또는 **패치와 러시아어 번역**(`Patch-RU`) 아카이브를 다운로드합니다.
3. Antigravity를 종료합니다(macOS에서는 `Cmd+Q`로 완전히 종료).
4. **ZIP 압축 파일을 별도 폴더에 완전히 압축 해제**합니다:
   - **Windows:** ZIP 우클릭 → **모두 추출**.
   - **Linux:** 압축 해제 후 필요 시 실행 권한 부여(`chmod +x УСТАНОВИТЬ.sh`).
   - **macOS:** Gatekeeper가 `УСТАНОВИТЬ.command`를 차단하면 우클릭 → **열기**(또는 압축 해제 폴더에서 `xattr -dr com.apple.quarantine .` 실행).
5. **УСТАНОВИТЬ.vbs**(Windows), **УСТАНОВИТЬ.sh**(Linux) 또는 **УСТАНОВИТЬ.command**(macOS)를 실행합니다. 필요 시 **Выбрать…**로 폴더나 `Antigravity.app`을 지정하고 **УСТАНОВИТЬ**를 누릅니다(macOS에서는 서명 변경 확인 필요).
6. 성공 메시지가 표시되면 Antigravity를 실행합니다.

Google은 러시아, 벨라루스, 북한 등을 지원 국가로 분류하지 않습니다. VPN과 패치는 공식 접근 방식이 아니며 모델 접근은 Google의 계정 및 서비스 확인에 따라 결정됩니다. [Antigravity 공식 FAQ](https://antigravity.google/docs/faq).

## 원본 복원

Antigravity를 종료한 뒤 압축 해제한 폴더에서 설치 프로그램을 다시 열고 **ВОССТАНОВИТЬ**를 누릅니다. 설치 시 생성된 전체 백업을 사용하여 복원합니다(macOS에서는 원래 Google 서명 및 Developer ID 공증 포함).

## 호환성 및 검증 현황

- **Antigravity App 2.37.0**을 지원합니다(버전 및 체크섬을 확인하며 불일치 시 중단됩니다. 앱 업데이트 후에는 새 버전용 패키지가 필요합니다).
- **Windows 10/11 x64:** 두 변형 설치, 재설치, 변형 전환, 롤백, 쓰기 권한 부족 시 차단 및 UI 번역(대화상자, 할당량, **모델 그룹 할당량 툴팁/안내** 포함)이 실제 환경에서 검증되었습니다.
- **Linux x64 및 ARM64:** `python3` + `python3-tk`, 그래픽 데스크톱 및 쓰기 권한이 필요합니다(시스템 폴더인 경우 `sudo`로 실행 가능, 백업은 호출 사용자의 `~/.local/share/antigravity-ru-patcher`에 저장). GitHub Actions의 `ubuntu-24.04`(x64) 및 `ubuntu-24.04-arm`(ARM64) `Xvfb` 환경에서 설치, 재설치, 교차 변형 전환/롤백 및 Liquid Glass UI가 검증되었습니다.
- **macOS Intel 및 Apple Silicon(실험적):** **Python 3가 필요하지 않습니다**. `/Applications`가 읽기 전용이면 `Antigravity.app`을 `~/Applications`로 옮기세요. GitHub Actions(`macos-15` Apple Silicon 및 `macos-15-intel` x64)에서 설치, 재설치, 교차 변형 전환, Google 서명 정밀 복원 롤백(`codesign --verify --deep --strict` 및 `spctl --assess` `Notarized Developer ID`), `WKWebView` 실행, `Antigravity` + `language_server` 20초 정상 구동, `antigravity://` 등록 및 격리된 Keychain 동작이 검증되었습니다. 서명 변경(`cdhash`)으로 인해 기존 Keychain 항목이 재허용을 요청할 수 있으며, macOS에서의 실제 사용자 Google OAuth 대화형 로그인은 테스트되지 않았습니다. 자세한 내용은 [macos/README.md](macos/README.md)를 참고하세요.
- 지역 패치는 `language_server` 내 23개의 `ineligible` 문자열을 동일 길이 문자열로 대체하며, `Patch-RU`는 `app.asar`에 번역 엔진과 사전을 추가합니다(대화상자, 할당량 및 모델 그룹 툴팁 포함). 외부 사이트, 서드파티 플러그인 및 서버 메시지는 영어로 남을 수 있습니다.

## 출처

번역에 사용한 프로젝트와 저작자, 라이선스는 [러시아어 문서](README.md#благодарности-и-исходные-проекты)를 참고하세요. 원본 라이선스는 `localization/upstream`에 있습니다.
