# Nelta — Multi-AI Precision Cockpit Workbench

**Nelta**는 로컬 PC(`127.0.0.1`)에서는 코드 분석·Diff 미리보기·안전 패치 워크벤치로 동작하고, 선택형 AWS Lambda/DynamoDB 배포 시 모바일 PWA에서 여러 AI 제공사와 웹 검색을 한곳에서 통합 사용하는 프라이빗 BYOK(Bring Your Own Key) AI 워크스페이스입니다.

> Zero external JS CDN · Python Standard Library Only · Custom `Nelta Sans` Font · `Ctrl+K` Command Palette · 0KB Procedural Web Audio Alerts

---

## 스크린샷 미리보기

| Dark + `Ctrl+K` 커맨드 팔레트 | Light Precision Cockpit |
| :---: | :---: |
| ![Dark Precision Cockpit + Ctrl+K](docs/screenshots/cockpit-dark-palette.png) | ![Light Precision Cockpit](docs/screenshots/cockpit-light.png) |

| Winter (`Nelta Crystal Fold`) | Mobile PWA (`390px`) |
| :---: | :---: |
| ![Winter Crystal Fold](docs/screenshots/cockpit-winter-crystal.png) | <img src="docs/screenshots/mobile-pwa-390.png" alt="Mobile PWA 390px" width="240"> |

---

## 주요 기능

### 1. Nelta Precision Cockpit UI
- **90% 매트 티타늄 / 10% 버밀리온(`#FF5A36` · 라이트 `#E54826`)** 절제된 계기판 디자인과 전용 파생 서체 **`Nelta Sans`** (`JetBrains Mono` 수치·단축키 `tabular-nums`) 적용.
- **3종 테마 & 7종 시그니처 배경:** Dark(옵시디언 티타늄) · Light(펄 글래스) · Winter(**`Nelta Crystal Fold`** 프로스트 글래스 컴포저 & 오리가미 결정 이스터에그).
- **실시간 다국어 전환 (`KO` / `EN` / `JA`):** 새로고침 없이 헤더·사이드바·설정·개발 모드·커맨드 팔레트 문구를 즉시 전환합니다.
- **5패널 컴팩트 설정 창 (`#settingsDialog`):** PC에서는 좌측 5레일(`일반 · 동기화/백업 · 웹 검색 · API/크레딧 · 데이터`), 모바일 PWA(`390px`)에서는 상단 가로 스냅 칩 바로 자동 전환됩니다.
- **`Ctrl+K` 커맨드 팔레트:** 입력창 포커스 중에도 `Ctrl+K`(macOS `Cmd+K`), 입력창 외부에서는 `/`로 즉시 열어 새 대화·설정·개발 모드·웹 검색 토글·테마 3종·프리셋·응답 스타일·모델 전환·최근 대화를 키보드(`↑↓`/`Enter`/`Esc`)만으로 실행할 수 있습니다.
- **0토큰 오토파일럿 개발 모드 (`--dev-mode` 옵트인):** 요청 문구를 0토큰 로컬 규칙으로 분석해 모드(자동 수정 루프 / 빠른 수정 / 심층 검토)·추천 파일·AI 역할을 자동 제안하며, 모든 코드 적용 전 Diff 미리보기·SHA-256 `plan_digest` 검증·자동 백업/되돌리기를 거칩니다.

### 2. 멀티채널 알림 & 0KB 프로시저럴 사운드
- **외부 오디오 파일(`.mp3`/`.wav`) 0개:** Web Audio API 프로시저럴 합성 엔진(`window.NeltaNotify`)과 `DynamicsCompressorNode` 리미터로 클리핑 없이 4종 프리셋(`off`, `soft`, `chime`, `cockpit`)과 3단계 볼륨(`낮음`/`보통`/`높음`)을 제공합니다.
- **컨텍스트 어웨어 2-티어 알림:** 포그라운드에서는 정밀 효과음만 재생하고, 백그라운드(탭 비활성/최소화)에서 긴 채팅 응답(`>= 3초`), 개발 작업 완료, 오류 발생 시 OS 알림·탭 타이틀 배지·앱 배지·진동을 조합해 알려줍니다.
- **프라이버시 마스킹 & 야간 무음:** OS 알림은 기본 `OFF`(사용자 명시적 활성화 시에만 권한 요청), 잠금화면 내용 숨김 기본 `ON`(대화·코드·오류 원문 미노출), 야간 방해 금지(`23:00–07:00`) 시 사운드·진동을 자동 침묵시킵니다.

### 3. 멀티 AI (BYOK) & 과금 방지 웹 검색
- **지원 제공사:** OpenRouter, OpenAI, Anthropic, Google AI Studio(Gemini), Meta Model API, Google Antigravity(PC 로컬 `agy` CLI).
- **난이도별 자동 배분 & 2차 AI 교차 검토:** 질문 난이도에 따라 경량/상급 모델을 자동 배분하고, 필요 시 답변 하단의 **두 번째 AI 활성화**로 초안 검토 및 최종 답변 정제가 가능합니다.
- **다단계 웹 검색 & 과금 방지:** `Tavily` → `Brave Search`(사용자 지정 월간 상한 도달 시 자동 차단) → `Naver 검색 API` → 무료 내장 검색(위키·금융·뉴스) 순으로 자동 이어쓰기합니다.
- **선택형 AWS 모바일 PWA 동기화:** `aws-cloud/deploy.ps1`로 개인 AWS Lambda Function URL + DynamoDB 테이블에 비공개 모바일 웹앱(PWA)을 배포해 PC와 모바일 간 대화·설정을 동기화할 수 있습니다. (자세한 배포 절차는 [aws-cloud/README.md](aws-cloud/README.md) 참조)

---

## 보안 아키텍처

- **로컬 루프백 전용 바인딩:** 데스크톱 서버는 `127.0.0.1`에만 바인딩하며 외부 네트워크에 포트를 노출하지 않습니다.
- **`Host` / `Origin` / `Sec-Fetch-Site` 3중 CSRF 차단:** 모든 로컬 API 요청의 `Host`와 `Sec-Fetch-Site`를 검증해 크로스사이트 요청을 즉시 `403`으로 차단하고, 상태 변경(`POST`/`PUT`/`DELETE`/`OPTIONS`)은 정확히 일치하는 로컬 `Origin` 헤더를 필수로 요구합니다.
- **SSRF & 리다이렉트 토큰 유출 차단:** 클라우드 동기화(`/api/cloud/connect`)와 이미지 프록시는 DNS 해석 IP 전수 검사를 통해 사설·루프백·링크로컬·메타데이터(`169.254.169.254`) IP를 원천 차단하며, 인증 헤더가 포함된 동기화 요청의 외부 리다이렉트를 금지합니다.
- **Strict CSP (`script-src 'self'`) & 완전 0건 `innerHTML`:** 외부 CDN JavaScript 0개, `script-src`에서 `'unsafe-inline'` 제거(`object-src 'none'`), `HSTS`/`X-Frame-Options: DENY`/`COOP`/`CORP`/`Permissions-Policy` 적용. 전 프론트엔드 JS에서 `innerHTML`/`outerHTML`/`insertAdjacentHTML`·`window.confirm()` 0건, URL 화이트리스트·JSON 프로토타입 오염 방어 적용.
- **`--dev-mode` 기본 비활성화 + 심볼릭 링크·NTFS 정션 차단:** 일반 실행(`python server.py`) 시 `/api/dev/*`는 모두 `403`으로 격리되며, `--dev-mode` 실행 시에도 워크스페이스 외부 경로·심볼릭 링크·Windows NTFS 정션을 이중 차단하고, 명령 출력·API 에러의 API 키/토큰 패턴을 실시간 마스킹합니다.
- **API 키 격리 & IP별 브루트포스 방어:** PC에서는 Windows DPAPI 암호화 파일에 보관하며 DynamoDB·로그에는 절대 저장하지 않습니다. AWS Lambda 인증은 소스 IP별로 실패 횟수를 격리해 외부 스캐너에 의한 정상 사용자 잠금(DoS)을 방지합니다.

---

## 실행 방법

### 요구 사항
- **Python 3.9 이상** (표준 라이브러리만 사용, 추가 `pip` 패키지 불필요)
- Windows에서 데스크톱 앱 창 모드 사용 시 Microsoft Edge 권장 (미설치 시 기본 브라우저로 자동 열림)

### 1) 일반 안전 모드 실행 (기본값 · 개발 모드 비활성화)
```bash
python server.py
```
- `127.0.0.1` 임시 포트에 바인딩되며 `/api/dev/*` API는 비활성화(`403`) 상태로 안전하게 실행됩니다.

### 2) 개발 모드 옵트인 실행
- **Windows 원클릭 실행:** `run-dev.bat` 더블클릭 (또는 설치 후 시작 메뉴의 **`Nelta (Dev Mode)`**)
```bash
# 선택: 원하는 개발 모드 암호 지정 (미지정 시 세션용 1회성 암호를 터미널에 출력)
set ORBIT_DEV_PASSWORD=your-strong-passphrase
python server.py --dev-mode
```
- PowerShell 예시:
```powershell
$env:ORBIT_DEV_PASSWORD = "your-strong-passphrase"
python server.py --dev-mode
```
- 선택 옵션: `--port 8765` (고정 포트 바인딩, 여전히 `127.0.0.1` 전용), `--no-browser` (브라우저 창 자동 실행 생략).

### 3) Windows 바로가기 설치 (선택)
- `install.bat`을 실행하면 `%LOCALAPPDATA%\Programs\ORBIT AI Studio`에 복사하고 바탕 화면·시작 메뉴에 **Nelta** 바로가기를 생성합니다.

---

## 선택형 AWS Lambda 환경변수 (`ORBIT_*`)

모바일 PWA 동기화를 배포할 때 `aws-cloud/lambda_function.py`가 참조하는 환경변수입니다. **실제 키 값은 절대 코드나 저장소에 커밋하지 마세요.**

| 환경변수 | 필수 여부 | 용도 |
| --- | --- | --- |
| `TABLE_NAME` | 필수 (AWS) | 대화·설정 동기화용 DynamoDB 테이블 이름 |
| `SYNC_SECRET` | 필수 (AWS) | 개인 연결 암호 (콤마 구분으로 다중 사용자 프로필 분리 가능) |
| `ORBIT_OPENROUTER_KEY` | 선택 | 서버 측 공용 OpenRouter API 키 (미설정 시 기기 BYOK 사용) |
| `ORBIT_OPENAI_KEY` | 선택 | 서버 측 공용 OpenAI API 키 |
| `ORBIT_ANTHROPIC_KEY` | 선택 | 서버 측 공용 Anthropic API 키 |
| `ORBIT_GOOGLE_KEY` | 선택 | 서버 측 공용 Google AI Studio (Gemini) API 키 |
| `ORBIT_TAVILY_KEY` | 선택 | 서버 측 Tavily 웹 검색 API 키 |
| `ORBIT_BRAVE_KEY` | 선택 | 서버 측 Brave Search API 키 |
| `ORBIT_NAVER_ID_KEY` | 선택 | 서버 측 Naver 검색 API Client ID |
| `ORBIT_NAVER_SECRET_KEY` | 선택 | 서버 측 Naver 검색 API Client Secret |
| `ORBIT_DAILY_CHAT_LIMIT` | 선택 | 모바일 PWA 일일 채팅 요청 상한 (기본값 `200`) |

---

## 하위 호환성 안내 (Hard Freeze 식별자)

기존 사용자 데이터·설치 경로·AWS 동기화 인프라와의 무중단 하위 호환을 위해 아래 내부 식별자는 리브랜딩(`Nelta`) 이후에도 의도적으로 유지(동결)됩니다.

- 로컬 데이터 저장 경로: `%LOCALAPPDATA%\Orbit AI Studio`
- Windows 기본 설치 경로: `%LOCALAPPDATA%\Programs\ORBIT AI Studio`
- AWS Lambda 환경변수 접두사: `ORBIT_*` (`aws-cloud/lambda_function.py`)
- DynamoDB 테이블/스키마 구조 및 동적 매니페스트 라우트: `/manifest.webmanifest`
- 브라우저 `localStorage` 키 접두사: `prism_*`
- Service Worker 캐시 접두사: `orbit-shell-`

---

## 폰트 라이선스 안내 (`Nelta Sans`)

본 저장소에 포함된 **`Nelta Sans`** (`NeltaSans-Regular.woff2`, `NeltaSans-Bold.woff2`)는 Paperlogy(SIL OFL 1.1)를 기반으로 제작된 파생 브랜드 서체이며, **SIL Open Font License, Version 1.1 (OFL-1.1)** 조건으로 배포됩니다. 자세한 전문과 고지 사항은 [OFL-LICENSE.txt](OFL-LICENSE.txt)를 참고해 주세요.
