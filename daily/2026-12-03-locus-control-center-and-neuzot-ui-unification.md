---
date: 2026-12-03
type: daily
milestone: M2-M3
tags:
  - devlog
  - neuzot-0s
  - locus
  - control-center
  - neuzot-ui
  - wayland
  - wgpu
  - raycast-ui
blog_ready: ready
summary: "Raycast 스타일 Omni-Locus·Control Center 구축, neuzot-ui 공용 Liquid Glass 렌더러 추출, Portal/Polkit 네이티브 GUI 통일 및 Space↔MangoWC 양방향 연동으로 M0~M3 100% 달성"
---

# 2026-12-03 — Omni-Locus · 통합 제어 센터 · `neuzot-ui` Liquid Glass GUI 전면 통일

## 1. 일일 작업 요약 (TL;DR)
- **핵심 달성:**
  1. `neuzot-shell` 위에 Raycast 딥 옵시디언 Liquid Glass 스타일의 **Omni-Locus · Spaces 팔레트**(`Super+Space`)와 **통합 제어 센터**(PipeWire · NetworkManager · BlueZ · `wlr-randr`)를 구축.
  2. `neuzot-shell` 내부의 `wgpu` + `liquid_glass.wgsl` + `glyphon` + `lucide` 렌더러를 공용 크레이트 **`crates/neuzot-ui` (`glass-renderer` 피처)**로 추출.
  3. 추출한 `neuzot-ui`를 즉시 적용해 **`neuzot-portal` 파일 피커**와 **`neuzot-polkit` 인증창**을 TUI(`kitty`)에서 네이티브 Wayland Liquid Glass GUI로 승격하고, **Space ↔ MangoWC 태그(`T1`~`T9`) 양방향 자동 동기화**까지 완료.
  4. 잔여 `org.kde.gwenview` Flatpak 제거로 **M0 · M1 · M2 · M3 마일스톤 100% 완료** 달성 (전체 10개 크레이트 **121 passed / 0 failed, 0 warnings**).
- **변경/영향 범위:**
  - `proj/neuzot`: 커밋 `4e9e040`, `8bcdf4d`, `cd82deb`, `54d7565`, `ca211d6`, `8c3ae57`
  - `ruukr` (홈 루트): 커밋 `d43af44` (`~/.config/mango/bind.conf` `Super+Space` 바인딩)
  - 배포 바이너리: `~/.local/bin/rice-shell`, `~/.local/bin/neuzot-portal`, `~/.local/bin/neuzot-polkit`
- **관련 문서:** [[roadmap]], [[ADR-001-zero-gtk-qt-de-strategy]], [[ADR-002-neuzot-0s-naming-and-no-fs-vision]]

---

## 2. 엔지니어링 로그 & 트러블슈팅

### 2.1. Raycast 스타일 Omni-Locus · Spaces 팔레트 구축 (`4e9e040`, `d43af44`)
- **문제 / 목표:** `neuzot-store`의 Spaces·객체 그래프와 기존 앱 런처·시스템 명령을 키보드 중심으로 통합 제어할 중앙 플로팅 커맨드 팔레트(`SurfaceMode::Locus`) 구축.
- **해결 및 구현:**
  - `state/locus_state.rs`: `@`(Spaces), `>`(Commands), `#`(Tags) 접두사 필터링, Space 스코프 전환, `Ctrl+K` Action Panel, `Ctrl+M` Mirror Picker, `Ctrl+I` Inspector, 인라인 Space 생성 폼 상태 구현.
  - `services/store_client.rs`: Wayland `calloop` 이벤트 루프를 블로킹하지 않도록 전용 워커 스레드에서 `zbus::blocking`으로 `org.neuzot.Store` 호출 후 채널 회신.
  - `ui/locus.rs` & `locus_controller.rs`: 3-Zone Raycast 아키텍처(`780×520` 중앙 `Layer::Overlay`) + `Super+Space`(`rice-shell ipc locus toggle`) 연결.
- **트러블슈팅 (실화면 시각 검증 루프):**
  - **증상:** 첫 `grim` 실화면 캡처에서 다크 배경이 짙은 차콜이 아닌 밝은 회색으로 떠 보이고, 리스트 마지막 행의 아이콘/배지가 푸터와 겹침.
  - **원인 분석:** `wgpu` sRGB 스왑체인에서 셰이더에 넘긴 선형 RGBA `[0.082, 0.086, 0.105]`가 감마 인코딩 후 `#52545C`로 밝게 변환됨. 또한 텍스트는 `clip_y`가 적용됐으나 캡슐/아이콘은 뷰포트 하단 경계 체크가 느슨했음.
  - **해결:** 배경을 선형 `[0.014, 0.015, 0.020, 0.95]`로 보정하고, 행 전체 높이(`y + rh <= body_bottom - 2*s`) 클리핑 및 `measure_cursor_offset` 기반 제목–`#태그` `10px` 정밀 정렬을 적용.
- **검증 결과:** 2차 실화면 캡처에서 Raycast 딥 옵시디언 글래스 톤, `Neuzot-Dev` 실데이터 객체 및 태그 간격, 푸터 경계 무결성 확인.

### 2.2. 통합 제어 센터 구축 (`8bcdf4d`)
- **문제 / 목표:** Zero GTK/Qt 환경에서 PipeWire 오디오, NetworkManager, BlueZ, `wlr-randr` 디스플레이 모드를 한곳에서 제어하는 네이티브 UI 필요.
- **트러블슈팅:**
  - **증상:** 초기 시스템 프로브 시 `bluetoothctl show`가 응답 없이 무한 대기.
  - **원인 분석:** 테스트 데스크톱 호스트에 블루투스 어댑터(`/sys/class/bluetooth`)가 없어 `bluetoothctl`이 BlueZ 컨트롤러를 기다리며 블로킹됨.
  - **해결:** `control_backend.rs`에서 `/sys/class/bluetooth` 존재·비어있음 여부를 먼저 0ms로 검사하고, 실제 호출 시에도 `timeout 1.5s` 가드와 전용 워커 스레드를 적용.
- **검증 결과:** `wpctl` / `nmcli` / `wlr-randr` 파서 단위 테스트 통과 및 `Audio`(45% 볼륨바·Sink 전환) / `Display`(5120×2160 @ 120Hz 모드 목록) 실화면 캡처 검증 완료.

### 2.3. `crates/neuzot-ui` 공용 Liquid Glass GPU 렌더러 추출 (`cd82deb`)
- **문제 / 목표:** `neuzot-shell`에만 묶여 있던 `wgpu` + `liquid_glass.wgsl` + `glyphon` + `lucide` SVG 렌더러를 추출해 다른 데몬 앱(`neuzot-portal`, `neuzot-polkit`)도 동일한 디자인 시스템을 공유하게 함.
- **해결 및 구현:**
  - `crates/neuzot-ui/Cargo.toml`에 optional `glass-renderer` 피처를 도입해 기본 레이아웃(`taffy`) 빌드는 GPU 의존성 0을 유지.
  - `GlassSurfaceTheme` 트레이트(`specular_strength`, `is_light`)와 `TextMeasurer` 트레이트를 `neuzot_ui::glass`로 정의하고, 19개 Lucide SVG와 `liquid_glass.wgsl`을 `crates/neuzot-ui/`로 이관.
  - `apps/neuzot-shell`의 중복 코드를 제거하고 `neuzot-ui` 소비 구조로 전환.
- **검증 결과:** `cargo test -p neuzot-ui` (기본 4/4, `--all-features` 5/5) 및 전체 워크스페이스 0 warning 통과.

### 2.4. `neuzot-portal` & `neuzot-polkit` 네이티브 Liquid Glass GUI 승격 (`54d7565`, `ca211d6`)
- **문제 / 목표:** 파일 열기/저장(`neuzot-portal`)과 관리자 인증(`neuzot-polkit`) 시 터미널(`kitty`) TUI가 뜨던 이질감을 해소하고 OS 전체 GUI를 통일.
- **해결 및 구현:**
  - 기존 전략 트레이트(`PickerBackend`, `AuthUiBackend`) 덕분에 D-Bus 프로토콜 계층을 단 한 줄도 수정하지 않고 `NeuzotGlassGuiBackend`와 `NeuzotUiAuthBackend`를 추가 (`NEUZOT_PORTAL_UI=tui`, `NEUZOT_POLKIT_UI=tui` 폴백 유지).
  - `neuzot-portal`: `Open` 시 `org.neuzot.Store` `GetActiveSpace` 기반 No-FS Object/Space 뷰 기본 표시 + `Ctrl+F` POSIX 토글 + `Save`/`Directory` 지원.
  - `neuzot-polkit`: `0600` 시크릿 파일 핸드오프·제로와이프 및 인메모리 `Drop` 제로와이프를 유지한 `520×276` 인증 다이얼로그 구현.
  - 종료 시 `wgpu::Surface` 크래시 방지를 위해 항상 `renderer = None` 후 `layer_surface = None` 순서로 드롭.
- **검증 결과:** `neuzot-portal.service` / `neuzot-polkit.service` `active` 확인 및 `Open File` / `Save File` / `Authentication Required` 실화면 캡처 정상 확인.

### 2.5. Space ↔ MangoWC 태그(`T1`~`T9`) 양방향 자동 연동 (`8c3ae57`)
- **문제 / 목표:** Locus에서 Space를 전환할 때 데이터 컨텍스트(`org.neuzot.Store`)뿐 아니라 실제 화면 워크스페이스(MangoWC 태그)까지 함께 전환되도록 결합.
- **해결 및 구현:**
  - `LocusState::tag_for_space()` / `space_for_tag()`: Space ID 오름차순으로 안정적인 1:1(`1..=9`) 매핑 유지.
  - **정방향 (Locus → MangoWC):** Space 선택 시 `SetActiveSpace` + `mango_ipc::switch_tag(tag)` 동시 실행.
  - **역방향 (MangoWC → Store):** `MangoEvent::TagsUpdated` 수신 시 태그가 변경되면 해당 Space로 `SetActiveSpace` 자동 동기화 (`neuzot-portal`과 즉시 일치).
- **검증 결과:** 전체 워크스페이스 **121 passed / 0 failed (0 warnings)**, `neuzot-shell.service` `active` 확인.

---

## 3. 학습 노트 (Rust / Wayland / Linux)
> *Spring / React 관점 비유 포함*

- **핵심 개념 1 — Cargo Optional Features로 공용 UI 크레이트 경량화 (`glass-renderer`):**
  - **Spring/JS 비유:** Spring Boot Starter나 npm 패키지에서 핵심 도메인(`core`)과 무거운 렌더링 어댑터(`renderer-wgpu`)를 분리하는 것과 같다. `neuzot-ui`를 기본 의존하면 `taffy` 레이아웃과 토큰만 들어오고, GPU 렌더링이 필요한 앱만 `features = ["glass-renderer"]`를 켜서 `wgpu`/`glyphon`을 당겨온다.
- **핵심 개념 2 — Strategy Pattern 트레이트(`PickerBackend`, `AuthUiBackend`)의 위력:**
  - **Spring 비유:** `@Service` 인터페이스 뒤에 구현체만 갈아끼우는 DI 패턴과 동일하다. 초기 M0/M1에서 `KittyBuiltinBackend`로 빠르게 E2E를 검증해 두고, M2에서 `neuzot-ui`가 완성되자 D-Bus 핸들러 수정 없이 `NeuzotGlassGuiBackend` / `NeuzotUiAuthBackend`로 무중단 교체할 수 있었다.
- **핵심 개념 3 — sRGB Swapchain과 선형 RGBA 색공간:**
  - **React/CSS 비유:** CSS `#141519`는 이미 sRGB 감마가 적용된 값이지만, `wgpu`의 `Rgba8UnormSrgb` 타겟은 셰이더 출력을 선형(Linear)으로 가정하고 자동으로 감마 인코딩(약 $x^{1/2.2}$)을 적용한다. 따라서 선형 `0.08`을 넣으면 화면에는 $0.08^{1/2.2} \approx 0.32$의 밝은 회색으로 보인다. 진한 다크 서페이스를 얻으려면 선형 `0.012~0.015` 대역을 써야 한다.
- **핵심 개념 4 — Wayland + wgpu 리소스 Drop 순서:**
  - `wgpu::Surface`는 내부적으로 `wl_surface` 포인터를 참조한다. Rust 구조체 필드는 선언 순서대로 드롭되므로, 종료 시 `renderer = None`을 `layer_surface = None`보다 먼저 명시적으로 해제해야 EGL/Vulkan 드라이버의 Use-After-Free 크래시를 막을 수 있다.

---

## 4. 블로그 글감 포인트 & 다음 할 일
- **블로그 포인트:**
  1. *"GTK/Qt 없이 Rust + wgpu로 만든 Raycast 스타일 OS 셸, 파일 피커, Polkit 인증창을 단일 `neuzot-ui` 크레이트로 통일한 과정"* (실화면 캡처 4종 포함)
  2. *"sRGB 스왑체인에서 다크 모드가 회색으로 뜨던 이유와 선형 RGBA 보정기"*
- **Next (M4 진입 준비):**
  - [ ] M4: Fedora Everything / `bootc`·OSTree 기반 `Neuzot 0S` 불변 OS 이미지 빌드 설계
  - [ ] (선택) Locus **Flows** (연속 모듈 워크플로우: 예: 번역 → 노트 저장 → Space 미러링) 프로토타입
