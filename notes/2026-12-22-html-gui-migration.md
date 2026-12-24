---
type: notes
date: 2026-12-22
status: draft
summary: 드로어 대시보드부터 HTML 화면을 시험하고 한글 입력, 접근성, 성능과 복구 동작을 검증하는 전환 계획이다.
tags: [neuzot, drawer, html, wayland]
---

# Neuzot GUI를 HTML로 전환하는 계획

2026-12-22 · 설계 초안 · [참조 소스](https://github.com/neuzot/neuzot/tree/da440baa472edeada42567f1dcb2387f38374172)

**목표**는 Neuzot의 화면을 HTML, Modern CSS, TypeScript로 작성하고 자체 위젯과 레이아웃 코드를 단계적으로 폐기하는 것이다. Rust는 앱 상태, OS 연동, 권한 검사와 창 관리를 맡는다. HTML 사용을 전제로 하되 엔진과 배포 방식은 첫 실험으로 결정한다.

첫 사용 시나리오는 [UX 지침](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/UX.md)의 대시보드 흐름이다. 사용자가 AI 대화를 쓰다가 사용량을 확인하고 Esc를 누르면 원래 탭, 초안, 커서, Drawer의 펼침 상태로 돌아온다.

## 1. 지금 어디를 나눌 수 있나

- [Drawer의 AI 탭](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/ui/ai_tab.rs#L324)은 대시보드에 본문 사각형을 넘긴다. 여기를 첫 교체 지점으로 쓴다. [사용량 집계](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/services/agent_metrics/analytics.rs), [잔액 검증](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/services/agent_metrics/credit.rs), [페이지 전환과 복귀](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/app/reducer.rs#L923)는 유지한다. 기존 HTML 시안에서 배치와 시각 요소를 참고하고 시안에 내장된 계정별 수치는 배포물에 넣지 않는다.
- [Drawer 창](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/main.rs#L155)은 Wayland Bottom 레이어의 `rice-shell-drawer`다. [컴포지터](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-comp/src/handlers.rs#L239)도 이 조합을 사용한다. 기존 창이 도킹, 예약 영역, 키보드 포커스, 프레임 제출을 계속 소유한다. HTML은 독립된 일반 창을 띄우지 않고 지정한 영역에 그린다.
- [현재 프레임 루프](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/main.rs#L389)에는 메모 분석·이미지 요청, 터미널 크기 동기화, IME 위치, 접근성 갱신이 섞여 있다. 각 화면을 옮기기 전에 관련 작업을 상태 변경 또는 프레임 제출 시점으로 분리한다.
- [공통 설정](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/crates/neuzot-shell-common/src/config/ui_config.rs#L116)도 `neuzot-ui`의 언어와 치수를 참조한다. [공통 crate](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/crates/neuzot-shell-common/Cargo.toml)에서 렌더러와 접근성 기능까지 활성화하므로 서비스의 간접 의존성도 제거해야 한다.

## 2. 목표 구조

| 위치 제안 | 책임 |
|---|---|
| `apps/neuzot-drawer/web/` | 대시보드부터 화면별 HTML, CSS, TypeScript와 합성 데이터 예시를 관리한다. DOM이 배치, 스크롤, 화면 내부 포커스를 맡는다. |
| `apps/neuzot-drawer/src/presentation/` | Rust 상태를 화면에 필요한 값으로 좁히고, 허용한 이벤트를 기존 reducer에 전달한다. |
| `apps/neuzot-drawer/src/web_host/` | 엔진 수명, 버퍼, 입력, 접근성 연결을 담당한다. 두 번째 앱에서 재사용할 때 공통 부분만 `crates/`로 옮긴다. |
| `web/shared/` | 두 번째 화면부터 실제로 반복된 색, 간격, 글꼴, 모션, 아이콘과 작은 컴포넌트를 공유한다. |
| 기존 Rust 앱과 서비스 | 데이터 수집, 저장, PTY, 파일 접근, D-Bus, Wayland, 인증을 맡는다. |

처음에는 시맨틱 HTML, CSS 변수, Grid·Flex, 컨테이너 쿼리, TypeScript 모듈로 시작한다. 화면은 같은 인터페이스에 합성 데이터 또는 실제 Rust 연결을 꽂아 일반 브라우저에서도 개발할 수 있게 한다. 기존 [셸 치수와 색상](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/UX.md#셸-공통-ui-규칙)을 기준으로 테마를 변환하고, 혼용 기간에는 색상과 배율을 한 번만 변환한다. 별도 디자인 도구나 컴포넌트 프레임워크는 선행 조건으로 두지 않는다.

[앱 격리 규칙](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/ARCHITECTURE.md)을 유지한다. 웹 코드도 다른 앱의 내부 파일을 가져오지 않는다. 앱 간 통신에는 기존 D-Bus와 Unix 소켓을 쓰고, 앱 전용 화면 타입은 `neuzot-proto`에 추가하지 않는다.

## 3. 첫 구현 단위와 완료 조건

### A. 기준선과 화면 데이터

- [ ] 현재 네이티브 개요를 좁은 폭·넓은 폭, 한·영, 밝은·어두운 테마에서 기록한다. 같은 시나리오로 최초 표시와 재열기 지연, 스크롤 프레임 시간, 유휴 CPU, 자식 프로세스 포함 메모리(PSS)를 측정한다.
- [ ] `DashboardOverview`에 화면 세대 번호, 기간, 선택 구간, 서비스별 한도, 크레딧 표시 상태, 토큰 시계열, 웹 실행 수, 갱신 시각만 담는다. `DomainState`, 원본 로그, 요청 본문, 키와 인증 정보는 보내지 않는다. 잠금·만료 시 값 자체를 빼고 이미 표시한 값도 지운다.
- [ ] [개요의 대표 한도 선택](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/ui/dashboard/overview.rs#L128)과 [차트 구간·서비스별 합계](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/ui/dashboard/overview/chart.rs#L9)를 그리기 코드에서 Rust의 화면 데이터 생성 함수로 옮긴다. 기존 화면과 HTML이 같은 결과를 소비하도록 한다.
- [ ] 동일한 Rust 집계에서 합성 예시를 만들어 브라우저와 네이티브의 표시 결과를 대조한다. 미확인·조회 중·소진을 구분하고, T3의 현지 날짜 7일과 로컬 168시간을 구분한다. 기간 변경으로 한도와 잔액이 변하지 않아야 한다.

### B. 엔진과 실제 Drawer 합성

- [ ] [기존 GTK·Qt 비의존 방향](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/meta.md)을 고려해 [WPE WebKit과 WPEPlatform](https://wpewebkit.org/about/architecture.html)을 먼저 실험한다. Fedora 44 빌드 이미지에서 라이브러리, 개발 파일, 하위 프로세스, 배포 크기, 보안 업데이트 경로부터 확인한다. [Linux용 Tauri](https://v2.tauri.app/reference/webview-versions/)는 WebKitGTK를 사용하므로 일반 창에서 해당 의존성을 허용할 경우의 대안으로 둔다.
- [ ] 별도 실험 빌드에서 [WPEView와 WPEBuffer](https://wpewebkit.org/blog/2026-10-06-wpe-platform.html)를 기존 루프에 연결할 수 있는지 확인한다. 첫 장면은 투명 배경, 스크롤 목록, 입력칸, 팝업으로 충분하다. 공유 메모리로 픽셀과 입력부터 확인하고, GPU 버퍼의 포맷·동기화·반납과 실제 복사 비용을 측정한다. WPE의 Wayland 지원만으로 기존 레이어에 임베딩된다고 가정하지 않는다.
- [ ] [기존 합성 순서](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/crates/neuzot-ui/src/glass.rs#L1233)에 따라 Liquid Glass 바탕 → HTML 본문 → 네이티브 오버레이 순으로 한 번만 제출한다. 본문을 자르고 투명도, 가장자리, 스크롤, 분수 배율, 좌우 도킹을 확인한다. [컴포지터 블러](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-comp/src/blur.rs#L274)는 레이어에 따라 적용 범위가 다르므로 중첩 세션과 실제 DRM 화면에서 따로 확인한다.
- [ ] DOM, 셸, 최상위 팝업 중 하나만 입력을 처리한다. 포인터는 본문 기준 논리 좌표로 변환한다. Fcitx 한글 조합, 후보 창 위치, 조합 중 Enter, Esc로 팝업부터 닫기, Tab 왕복, 휠 통과, 클릭 누출, 접근성 트리 누락·중복을 확인한다. 실험용 입력칸은 제품 개요에서 제거한다.

**진행 판단** — 합성·입력·접근성·배포 중 하나라도 해결되지 않으면 기본값을 바꾸지 않는다. 엔진별 연결부만 교체할 수 있도록 A의 데이터와 웹 화면을 독립적으로 유지한다. 여러 앱으로 확대하기 전에 실측치와 필요한 자체 연결 코드의 유지비를 함께 기록한다.

### C. 개요를 실제로 연결하고 되돌릴 수 있게 만들기

- [ ] 실험 옵션으로 `DashboardPage::Overview`의 본문만 교체한다. 다른 페이지와 Git 상세는 기존 경로를 쓴다. HTML 본문 아래에 네이티브 본문, 클릭 영역, 접근성 노드를 중복 생성하지 않는다.
- [ ] [현재 ↑·↓ 탐색](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/wayland.rs#L1019)은 클릭 영역 수를 세므로 네이티브 본문을 끄면 동작하지 않는다. 표시 중인 데이터의 구간 목록을 기준으로 바꾸고, [접근성 이름과 선택 상태](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/apps/neuzot-drawer/src/accessibility.rs#L121)를 DOM에서도 제공한다. 마우스와 키보드가 같은 구간을 선택해야 한다.
- [ ] 기간 변경, 구간 선택, 허용된 상세 페이지 열기, 닫기만 기존 액션으로 변환한다. 현재 화면·세대·인덱스를 검사하고 오래된 응답과 중복 입력을 버린다. 예를 들어 W 키 한 번에 기간이 한 번 바뀌며, 차트 구간 선택은 기존 reducer가 초기화한다.
- [ ] 패키지에 포함한 로컬 리소스만 로드한다. [콘텐츠 보안 정책](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP)과 호스트의 탐색·네트워크 제한을 함께 적용한다. 사용자 텍스트는 데이터로 처리한다. 임의 파일 읽기, 명령 실행, 범용 IPC 호출을 웹에 노출하지 않는다.
- [ ] 웹 프로세스 종료, 첫 프레임 실패, 호환되지 않는 메시지, 연속 재시작을 주입한다. 입력 소유권을 회수하고 같은 Rust 상태에서 네이티브 개요로 복귀한다. 초안과 포커스가 유지되고, 명령이 재실행되지 않으며, 창을 닫은 뒤 불필요한 렌더링이 멈춰야 한다.

## 4. 확대 순서

1. **대시보드 전체** — 사용량, 한도, 비용, 활동, Git 상세 순서로 옮긴다. 한도 설정 변경과 복사는 조회용 기능과 별도로 권한 및 실패 처리를 검증한다.
2. **설정과 일반 창** — 시스템의 파일 설정으로 저장·오류 복구를 확인한다. 마우스 설정과 이미지 뷰어에서 일반 Wayland 창으로의 재사용을 확인한다. 기존 이미지 디코딩 한도와 장치 제어는 Rust에 둔다.
3. **Drawer 내부와 외곽** — 앱·파일 목록, 번역, AI, 메모, 터미널을 이전한다. 한글 조합, Rust의 UTF-8과 DOM의 UTF-16 선택 범위, 드래그, 클립보드, PTY 크기를 각 화면에서 확인한다. 이후 헤더·탭·사이드바·메뉴도 HTML로 통합한다. 최종적으로 창 관리와 검증된 GPU 효과만 네이티브에 남기는 것을 목표로 한다.
4. **독립 오버레이** — 알림·OSD·마우스 다이얼의 포커스 비점유와 클릭 통과부터 확인한다. 이어서 번역 팝업, Omni-Locus, 포털 파일 선택기의 포커스 획득·반납과 취소를 검증한다. 확대경의 화면 캡처와 GPU 확대는 별도 기능으로 유지한다.
5. **인증과 잠금** — KeyHub, Polkit, 잠금 화면은 별도 검토한다. 비밀 입력, 인증 판정과 [세션 잠금](https://wayland.app/protocols/ext-session-lock-v1)은 네이티브에서 관리한다. 렌더러가 중단돼도 잠금이 유지되고 인증은 승인 없이 종료돼야 한다. 이 조건을 충족할 때만 비민감 표시 영역을 옮긴다.

컴포지터 자체와 Store·Tray·Keymap 등 화면이 없는 서비스에는 HTML 엔진을 넣지 않는다. 각 단계에서 기본값을 전환한 뒤 문제가 생기면 이전 패키지로 복귀할 수 있는지 확인하고, 검증이 끝난 화면의 이전 구현을 제거한다.

## 5. 빌드, 검증, 기존 툴킷 제거

- [ ] 첫 배포 전 [Podman 빌드](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/os/Containerfile)에 고정된 프런트엔드 빌드 단계를 추가한다. 정적 산출물을 앱과 같은 버전으로 묶고, 런타임에는 엔진과 필수 리소스만 추가한다. 사용자 설치와 bootc 이미지를 모두 확인한다. 빌드·검증에 AI 호출이나 상시 개발 서버를 요구하지 않는다.
- [ ] 공용 `web/` 도입 시 [격리 테스트 입력 목록](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/tools/neuzot-lab/src/main.rs#L26)과 컨테이너 복사 목록을 함께 갱신한다. 오프라인 테스트에서 잠긴 의존성으로 빌드할 수 있게 준비한다. [OS 검증 스크립트](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/os/scripts/verify-os.sh#L25)의 기존 툴킷 경로 검사도 제거 시점에 교체한다.
- [ ] [기존 Lab](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/LAB.md)의 `desktop-state`, `drawer-stress`에 실제 HTML 본문 시나리오를 추가한다. `native-ime`는 GTK 입력 기준선으로만 사용하고 실제 HTML 입력도 별도로 검사한다. 이후 `memo-markdown`, `notify-osd`, `keyhub-gui`, `services`, `os`를 해당 단계에서 실행한다. 중첩 세션과 정적 OS 검사만으로 실기기 검증을 대체하지 않는다.
- [ ] 언어·테마 설정을 독립시키고, 네이티브 효과가 필요하면 해당 코드만 격리한다. 각 화면의 수동 좌표, 클릭 판정, 텍스트 측정, 위젯과 중복 접근성 코드를 제거한다. `cargo tree --workspace -i neuzot-ui`와 소스 검색으로 마지막 사용처를 확인한 뒤 workspace에서 제거한다. `neuzot-input`은 남은 입력 경로를 별도로 확인한다.
- [ ] 마지막으로 [아키텍처](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/ARCHITECTURE.md), [제품 원칙](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/meta.md), [UX 규칙](https://github.com/neuzot/neuzot/blob/da440baa472edeada42567f1dcb2387f38374172/UX.md)과 개발 절차를 확정된 구조에 맞춘다. 완료 기준은 일반 화면의 색·간격·배치 수정이 HTML과 CSS에서 끝나고, 시스템 기능과 인증이 웹 엔진의 수명에 종속되지 않는 상태다.
