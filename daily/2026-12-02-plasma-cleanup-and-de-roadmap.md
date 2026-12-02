---
date: 2026-12-02
type: daily
milestone: M0
tags:
  - devlog
  - fedora
  - dnf
  - plasma
  - roadmap
  - rice-de
blog_ready: draft
summary: "KDE Plasma 세션 제거, 시스템 GUI 툴킷 감사, rice-de 마스터 로드맵 수립 및 devlog-writer 에이전트 구축"
---

# 2026-12-02 — Plasma 세션 정리, DE 로드맵 수립 및 개발일지 에이전트 구축

## 1. 일일 작업 요약 (TL;DR)
- **핵심 달성:**
  - Fedora 45에서 KDE Plasma 세션(`plasma-desktop`, `plasma-workspace` 등 22개 패키지, 99 MiB)을 필수 패키지 보호 후 안전하게 제거
  - 현재 사용 중인 전체 GUI 툴킷 감사 및 GTK/Qt 배제 가능성 분석
  - 나만의 DE(`rice-de`) 5단계 마스터 로드맵([[roadmap]]) 및 핵심 아키텍처 전략([[ADR-001-zero-gtk-qt-de-strategy]]) 수립
  - `git bare` + `git worktree`(`devlog` 브랜치) 기반 Obsidian 개발일지 저장소 및 `devlog-writer` 스킬 구축
- **변경/영향 범위:**
  - 시스템 패키지: `dnf mark user` 8개 보호 + `plasma-desktop`, `plasma-workspace` 등 22개 제거
  - 신규 스킬: `~/.gemini/skills/devlog-writer/` (`SKILL.md` + 템플릿 3종)
  - 신규 워크트리: `/home/han/Documents/Obsidian Vault/DE-Devlog` (`devlog` 브랜치)

## 2. 엔지니어링 로그 & 트러블슈팅

### 2.1. KDE Plasma 세션 제거 시 보호 패키지 및 연쇄 삭제 방어
- **문제 / 목표:** MangoWC(`mango-rice.desktop`) 단독 사용 환경에서 불필요한 `plasma.desktop` 세션을 제거하되, 현재 사용 중인 `plasmalogin`·파일 포털·전원 관리·커서 테마가 망가지지 않아야 했다.
- **원인 분석 (근거):**
  - `/etc/dnf/protected.d/plasma-desktop.conf` 때문에 일반 `dnf remove plasma-desktop`은 차단됨.
  - `dnf remove --assumeno --setopt=protected_packages= plasma-desktop plasma-workspace` 시뮬레이션 결과, 총 55개(183 MiB)가 제거 목록에 올라왔으며, 그중 실제로 사용 중인 `xdg-desktop-portal-kde`(`mango-portals.conf`의 `FileChooser=kde`), `tuned`/`tuned-ppd`(enabled), `breeze-cursor-theme`(GTK3/4 커서 테마 `breeze_cursors`), `plasma-integration`, `qqc2-breeze-style`, `udev-hid-bpf`, `ddcutil`이 **미사용 의존성(autoremove)**으로 함께 제거될 위험이 있었다.
- **해결 및 구현:**
  ```bash
  sudo dnf mark user xdg-desktop-portal-kde tuned tuned-ppd \
    breeze-cursor-theme plasma-integration qqc2-breeze-style \
    udev-hid-bpf ddcutil
  sudo dnf remove -y --setopt=protected_packages= plasma-desktop plasma-workspace
  ```
- **검증 결과:**
  - 총 22개 패키지(99 MiB)만 깔끔하게 제거됨.
  - `/usr/share/wayland-sessions/`에 `mango-rice.desktop`만 잔존 확인.
  - `plasma-login-manager`(`plasmalogin.service` enabled), `dolphin`, `polkit-kde` 및 보호한 8개 패키지 정상 유지 확인.

### 2.2. 시스템 GUI 툴킷 감사 & GTK/Qt 배제 진단
- **발견 사항:**
  - 현재 상시 실행 툴킷: Rust 네이티브(`rice-shell`), GPUI(`Zed`), Qt6(`plasmalogin`, `xdg-desktop-portal-kde`), GTK3(`xfce-polkit`, `xdg-desktop-portal-gtk`, `firefox-devedition`), Chromium/Electron(Flatpak), GLFW/OpenGL(`kitty`), wlroots(`mango`).
  - `rpm -q --whatrequires 'libgtk-3.so.0()(64bit)'` 조회 결과, 호스트 `firefox-devedition`은 리눅스 Wayland에서도 GTK3 없이는 실행 불가하며 `libdecor`, `gstreamer1-plugins-bad-free`, `nvidia-settings` 등이 GTK3에 의존함.
  - 따라서 호스트 패키지 100% 강제 삭제 대신 **세션 런타임 Zero GTK/Qt + 무거운 앱 Flatpak 격리** 전략을 채택.

### 2.3. DM 전환 (`plasmalogin` → `greetd` + `tuigreet`) 및 잠재 버그 사전 차단
- **목표:** Qt6/KWin 기반 `plasmalogin`을 Rust 기반 `greetd`로 교체(자동 로그인 + 로그아웃 시 `tuigreet` TUI 폴백).
- **사전 발견한 치명적 버그 3건:**
  1. 기존 `/etc/greetd/config.toml`에 `user = "greeter"`가 적혀 있었으나, Fedora 45의 `greetd` 패키지 유저는 `greetd`(uid 964)여서 그대로 활성화하면 부팅 로그인 실패 위험.
  2. `/usr/share/wayland-sessions/mango-rice.desktop`의 `Exec=/ruukr/.local/bin/rice-session`이 존재하지 않는 구 경로여서 `/home/han/.local/bin/rice-session`으로 수정.
  3. `[initial_session]`이 누락되어 자동 로그인이 동작하지 않을 상태였으며, `/var/cache/tuigreet` 디렉토리도 미생성 상태였음.
- **해결 및 구현:**
  - `/etc/greetd/config.toml`에 `[initial_session]`(`han`, `/home/han/.local/bin/rice-session`) + `[default_session]`(`greetd`, `tuigreet`) 구성 및 `/var/cache/tuigreet`(`greetd:greetd`) 생성 + `restorecon`.
  - `sudo systemctl disable plasmalogin.service && sudo systemctl enable greetd.service` (현재 세션 유지, 다음 재부팅부터 적용).
- **검증 결과:**
  - `tomllib` 파싱 OK, `display-manager.service → /usr/lib/systemd/system/greetd.service`, SELinux `xdm_etc_t` 정상 확인. (`plasmalogin` 패키지는 재부팅 검증 통과 후 제거 예정)

### 2.4. `Neuzot 0S` 첫 네이티브 컴포넌트 `neuzot-portal` 개발 및 E2E D-Bus 검증
- **목표:** 외부 C/CLI 도구(`xdg-desktop-portal-termfilechooser`, `fzf`, `yazi`)나 GTK/Qt 포털 없이 Rust 단일 바이너리로 `FileChooser` + `Settings` XDG 포털 구현.
- **아키텍처 구현 (`~/.local/share/proj/neuzot-portal`, `proj/neuzot-portal`):**
  - `PickerBackend` trait(Strategy 패턴)으로 D-Bus 계층과 UI 피커 분리 → 현재 `KittyBuiltinBackend`(`kitty -e neuzot-portal picker`), 추후 M3에서 `neuzot-store` + `neuzot-ui` Liquid Glass Object Picker로 무중단 교체 가능.
  - `org.freedesktop.impl.portal.FileChooser` (`OpenFile`, `SaveFile`, `SaveFiles` + `Request.Close` 취소 처리)
  - `org.freedesktop.impl.portal.Settings` (`ReadAll`, `Read`, `ReadOne`, `version=2` — 다크모드 `color-scheme=1`, Liquid Glass `accent-color=(0.38, 0.65, 0.98)`)
  - 내장 `crossterm` TUI 피커 (`neuzot-portal picker`): 실시간 퍼지 필터링, 디렉토리 탐색, 다중 선택, 저장 파일명 입력, 숨김 파일 토글.
- **트러블슈팅:**
  - `xdg-desktop-portal` 재시작 직후 `journalctl --user -u xdg-desktop-portal`에서 `Error loading /usr/share/xdg-desktop-portal/portals/neuzot.portal: 허가 거부` 발견 → `sudo chmod 0644`로 해결.
- **검증 결과:**
  - `cargo test` 5/5 통과, 0 warning, 릴리스 바이너리 2.4 MiB (`/home/han/.local/bin/neuzot-portal`).
  - `busctl --user call org.freedesktop.portal.Desktop /org/freedesktop/portal/desktop org.freedesktop.portal.Settings ReadAll as 1 org.freedesktop.appearance`에서 `neuzot-portal`의 `color-scheme=1`, `accent-color=(0.38, 0.65, 0.98)` 정상 반환 확인 (`xdg-desktop-portal-kde` 실행 완전 제거).

### 2.5. 호스트 Qt/GTK 1차 다이어트 (40개 패키지, 90 MiB 확보)
- **제거 대상:** `xdg-desktop-portal-kde`, `dolphin`, `waybar`, `wofi`, `wlogout`, `quickshell`, `plasma-integration`, `qqc2-breeze-style` 및 미사용 의존성(`gtk-layer-shell`, `gtkmm3.0`, `kf5-*`, `qt5-qtquickcontrols*`, `baloo-widgets`, `konsole-part`, `kio-fuse` 등 총 40개).
- **검증 결과:** `xdg-desktop-portal.service`, `neuzot-portal.service` active 유지, `greetd`/`tuned`/`tuned-ppd` enabled 유지.

### 2.6. `greetd` 실부팅 검증 및 `plasma-login-manager` 제거 (16개, 179 MiB 확보)
- **검증 결과:** 재부팅 후 `greetd.service` active (4 MiB), `plasmalogin`/`kwin` 프로세스 0개, `neuzot-portal.service` 자동 활성화 확인 → **실행 세션 Qt 프로세스 0% 달성**.
- **정리:** `IBM Plex Sans KR`, `D2KodingLigature Nerd Font`, `Noto Sans CJK KR` 등 한글 폰트가 별도 설치되어 있어 `plasma-login-manager` 등 16개(179 MiB) 일괄 제거 완료.

### 2.7. M1-1: `neuzot-session.target` (`systemd --user` 세션 감독 전환)
- **구현:** `neuzot-session.target` + 6개 유닛(`neuzot-shell`, `neuzot-fcitx5`, `neuzot-xremap`, `neuzot-wallpaper`, `neuzot-clipboard-toast`, `neuzot-polkit`) 생성, `rice-session`(EXIT trap cleanup) 및 `rice-autostart`(환경 동기화 + `systemctl --user start --no-block neuzot-session.target`) 전환.
- **트러블슈팅:** `systemd-analyze --user verify` 실행 시 `neuzot-session.target`의 `DefaultDependencies=yes`와 서비스의 `After=neuzot-session.target` 간 **순환 순서(ordering cycle)** 발견 → 타겟에 `DefaultDependencies=no` 추가, 서비스 `After=graphical-session-pre.target`으로 수정해 `VERIFY_EXIT=0` 달성.

### 2.8. M1-2: `neuzot-polkit` 자체 개발 및 `polkitd` 등록 검증
- **목표:** GTK3 `xfce-polkit` / Qt6 `polkit-kde` 없이 순수 Rust + `zbus` Polkit 인증 에이전트 구축.
- **구현 (`~/.local/share/proj/neuzot-polkit`, `proj/neuzot-polkit`):**
  - `AuthUiBackend` trait(Strategy 패턴) — 1단계 `KittyPromptBackend`(`kitty -e neuzot-polkit prompt`, 0600 시크릿 파일 읽은 즉시 zeroize+삭제), 추후 M2/M3 `neuzot-ui` Liquid Glass 팝업으로 무중단 교체 가능.
  - `/usr/lib/polkit-1/polkit-agent-helper-1` PAM 헬퍼 연동 (`PAM_PROMPT_ECHO_OFF`, `PAM_ERROR_MSG`, `SUCCESS`/`FAILURE`, `CancelAuthentication` 취소 처리).
  - `XDG_SESSION_ID` + `org.freedesktop.login1.User.Display` fallback으로 세션 ID 자동 해석.
- **검증 결과:** `cargo test` 2/2 통과, 0 warning, 2.6 MiB 릴리스 바이너리 (`/home/han/.local/bin/neuzot-polkit`). `neuzot-polkit.service` 기동 시 `polkitd`에 `/org/neuzot/PolkitAgent` 정상 등록(메모리 5.1 MiB, `xfce-polkit` 프로세스 제거).

### 2.9. M1-3: `neuzot-notify` (`org.freedesktop.Notifications`) 구현 및 `rice-shell.sock` 직결
- **정리:** 기존 `xfce-polkit`, `polkit-kde` 및 `libxfce4ui`/`xfconf` 등 5개 패키지(4 MiB) 제거 완료.
- **구현 (`~/.local/share/proj/neuzot-notify`, `proj/neuzot-notify`):**
  - `org.freedesktop.Notifications` (Spec 1.2: `GetCapabilities`, `GetServerInformation`, `Notify`, `CloseNotification`, `NotificationClosed`/`ActionInvoked` 시그널) + `org.neuzot.Notifications` (`ListHistory`, `ClearHistory`, `SetDnd`, `GetDnd`).
  - `NotificationSink` trait(Strategy 패턴) — 1단계 `RiceShellToastSink`로 `$XDG_RUNTIME_DIR/rice-shell.sock`에 비동기 UnixStream으로 `toast ...` 직접 전송.
  - `~/.local/state/neuzot/notifications.jsonl` 영구 히스토리 + CLI (`neuzot-notify history|dnd|clear`).
- **검증 결과:** 0 warning, 단위 테스트 통과, 2.6 MiB 릴리스 바이너리 (`/home/han/.local/bin/neuzot-notify`). `neuzot-notify.service` 기동(메모리 5.3 MiB) 및 `busctl` 실시간 `Notify` → 토스트 발송·히스토리 조회 E2E 통과.

### 2.10. Big Pickle 워커 하네스 구축 및 M1-4 `neuzot-tray` 실전 완성
- **워커 파이프라인:** OpenCode Flatpak 내부 `/app/main/resources/opencode-cli` (`opencode/big-pickle`)를 `~/.local/bin/big-pickle` (`--archived --auto --cwd="$PWD"`)로 래핑하고 `big-pickle-worker` 스킬 구축.
- **루프·하네스 엔지니어링 트러블슈팅:**
  - 1회차 실행에서 Flatpak 샌드박스 안의 `big-pickle`이 호스트 `cargo`를 찾으려다 지연됨 → 워커는 순수 파일 작성만 수행하고, 컴파일·테스트는 호스트 하네스 전담으로 역할 분리(`SKILL.md` 반영).
  - 호스트 `cargo test` 하네스가 2건의 컴파일 에러(`TrayControlProxyProxy` 중복명, `zbus` v5 `request_name()` 반환 타입 `()`) 포착 → 루프 2회차에서 1.03초 만에 0 warning, 3/3 테스트 통과.
  - 오케스트레이터 코드 리뷰로 `org.neuzot.Tray` 버스 이름 등록 누락 1줄 보완.
- **검증 결과:** 2.5 MiB 바이너리(`/home/han/.local/bin/neuzot-tray`), `neuzot-tray.service` 기동(메모리 5.5 MiB) 즉시 실행 중 앱(`:1.329/StatusNotifierItem`) 자동 등록 및 `neuzot-tray list/count` E2E 통과.
- **GitHub 조직 정비:** `https://github.com/neuzot` 아래 `neuzot-portal`, `neuzot-polkit`, `neuzot-notify`, `neuzot-tray`, `devlog` 원격 연동 및 푸시 완료. 스코프는 **Minimal Linux 위 Mercury OS 철학 기반 DE 완성**에 집중하기로 확정.

### 2.11. M1-5: `neuzot-lock` 완성으로 M1 100% 달성
- **구현 (`~/.local/share/proj/neuzot-lock`, `proj/neuzot-lock`, `big-pickle` 위임 + 호스트 하네스 검증):**
  - `ext-session-lock-v1` (`smithay-client-toolkit 0.21`) + GPU 크래시 내성용 순수 `wl_shm` Liquid Glass 링 렌더러 (`render.rs`).
  - `/usr/sbin/unix_chkpwd` 기반 제로 C-바인딩 비밀번호 검증 (`auth.rs`).
  - `ext-idle-notify-v1` 유휴 감지 데몬 (`neuzot-lock idle --lock-secs 300`, `neuzot-idle.service`).
- **워커 튜닝 교훈:** `big-pickle` 프롬프트에 "ZERO warnings + no cargo"를 같이 걸면 `.cargo/registry`를 눈으로 끝없이 검수해 토큰을 낭비함 → "한 번에 작성하고 즉시 종료, 컴파일 검수는 호스트 하네스 전담" + `--title "[AGY→Pickle] ..."` / `[From: Antigravity Orchestrator]` 구분 태그 규칙으로 개선.
- **검증 결과:** 0 warning, 3/3 테스트 통과, 844 KiB 바이너리(`/home/han/.local/bin/neuzot-lock`), `neuzot-idle.service` 메모리 604 KiB 정상 기동. `github.com/neuzot/neuzot-lock` 푸시 완료.

### 2.12. M2-1: 공용 UI 코어 크레이트 `neuzot-ui` (`taffy` Flexbox/Grid) 구축
- **구현 (`~/.local/share/proj/neuzot-ui`, `proj/neuzot-ui`, `big-pickle` 원패스 + 호스트 하네스 2회 루프):**
  - `theme.rs`: `ThemeTokens::liquid_glass_dark()` / `liquid_glass_light()`, `Color::from_hex`.
  - `node.rs`: React/CSS 감각의 선언적 `UiNode` 빌더(`row`, `column`, `glass_card`, `solid`, `text`, `.grow()`, `.gap()`, `.padding()`).
  - `layout.rs`: `taffy 0.7` 기반 Flexbox/Grid 레이아웃 계산 → 렌더러 독립적 `DrawCommand`(`GlassRect`, `SolidRect`, `Text`) + Z-order 역순 `hit_test`.
- **검증 결과:** 루프 1회차(원패스 80초) → 호스트 `cargo test`(5초, `taffy 0.7` API 차이 4건 포착) → 루프 2회차(25초) → **1.49초 만에 0 warning, 4/4 단위 테스트 통과**. `github.com/neuzot/neuzot-ui` 푸시 완료.

### 2.13. `neuzot-lock` 실전 트러블슈팅 (`Protocol error 3`) 및 M3-1 `neuzot-store` 구축
- **트러블슈팅 (`neuzot-lock`):** 5분 유휴 후 `neuzot-idle`이 `neuzot-lock`을 실행했을 때, 초기 `output_state.outputs()` 생성과 `OutputHandler::new_output()` 콜백이 같은 `wl_output`에 `create_lock_surface`를 중복 호출 → `ext_session_lock_v1 error 3` 크래시 → Wayland 보안 스펙상 세션 영구 잠금 발생. `new_output()`에 중복 체크 가드 추가(`db86471`) 후 실잠금·해제 정상 검증 완료.
- **M3-1 `neuzot-store` 구현 (`~/.local/share/proj/neuzot-store`, `neuzot/neuzot-store`):**
  - `rusqlite` (bundled SQLite + FTS5) 기반 5개 테이블(`spaces`, `flows`, `objects`, `space_objects` N:M Mirroring, `object_tags`) + FTS5/LIKE 하이브리드 검색(한글/부분 문자열 지원).
  - `org.neuzot.Store` D-Bus 서버 + `neuzot-store.service` (`active`, 7.2 MiB) + CLI(`space`, `ingest`, `mirror`, `search`, `list`).
  - **검증:** 0 warning, 4/4 단위 테스트 통과, 4.2 MiB 바이너리(`/home/han/.local/bin/neuzot-store`). `DE-Devlog` 4개 문서 `ingest` 후 `busctl` 실시간 `Search("roadmap")` E2E 통과.

### 2.14. M3-2: `neuzot-portal` ↔ `neuzot-store` No-FS 브리지 완성
- **구현 (`~/.local/share/proj/neuzot-portal`):**
  - `store_client.rs`: `org.neuzot.Store` 동기/비동기 D-Bus 클라이언트 (`ListSpaces`, `ListObjects`, `Search`, `TouchObject`, `RegisterObject`).
  - `picker.rs`: `Open` 시 `neuzot-store`에 객체가 있으면 **기본 `[NEUZOT OBJECTS · No-FS]` 뷰**로 시작 — 상단 Space 탭(`Left`/`Right` 전환), 실시간 FTS5/한글 검색, 선택 시 `TouchObject`로 Frecency 자동 갱신, `Ctrl+F`로 언제든 POSIX 폴더 뷰 토글.
  - `file_chooser.rs`: `SaveFile` 완료 시 저장 경로를 자동으로 `neuzot-store` `Inbox`에 등록.
- **검증:** 0 warning, 5/5 테스트 통과, 릴리스 재설치 후 `neuzot-portal.service` + `neuzot-store.service` 동시 `active` 확인.
- **실전 트러블슈팅 (`b415b94`):** 브라우저 `Ctrl+O` 시 창이 깜빡이고 즉시 꺼짐 → 직접 재현 결과 `#[tokio::main]` 안에서 `zbus::blocking::Connection` 호출로 `Cannot start a runtime from within a runtime` 패닉 발생. `main()`을 동기 진입점으로 분리(데몬 모드에서만 `Runtime::new()`) 후 PTY 스모크 테스트(`HAS_NOFS_HEADER: True`, `HAS_ROADMAP: True`, `HAS_PANIC: False`) 통과.
- **M3-3 신뢰성 & Zero-Friction 고도화:** ADR-003 대응으로 `neuzot-store`에 SQLite WAL, `active_space` 영속화(`space use`, `GetActiveSpace`/`SetActiveSpace`), 유령 객체 `gc`, JSON 스냅샷 `backup` 탑재(6/6 테스트 통과). `neuzot-portal` `SaveFile` 자동 등록을 `active_space`로 직결.
- **M2 Cargo Workspace 모노레포 구축 (`~/.local/share/proj/neuzot`, `neuzot/neuzot`):** `crates/(neuzot-proto, neuzot-ui, neuzot-input)` + `apps/(neuzot-store, neuzot-portal, neuzot-polkit, neuzot-notify, neuzot-tray, neuzot-lock)` 9개 크레이트를 Strict DAG Clean-Cut 격리 규약(`ARCHITECTURE.md`)으로 통합. `cargo test --workspace` 0 warning · **26/26 통과**. 실측 RAM: `neuzot-*` 5개 데몬 합계 **28.9 MiB** (전체 RAM 31 GiB 중 0.09%).

## 3. 아키텍처 의사결정 (ADR)
- [[ADR-001-zero-gtk-qt-de-strategy]] — Build(`rice-shell`, `rice-ui`, `zbus` 데몬) / Adopt(`mango`, `greetd`, `yazi`) / Isolate(Flatpak) 경계 확정.
- [[ADR-002-neuzot-0s-naming-and-no-fs-vision]] — `Neuzot 0S` 브랜드 확정 및 Mercury OS 기반 No-Filesystem 전략.
- [[ADR-003-no-fs-risks-and-mitigations]] — No-Filesystem 4대 리스크(데이터 드리프트·분류 피로감·SPOF·코드 트리) 및 자작 DE 스택 3대 리스크 완화 전략.

## 4. 학습 노트 (Rust / Wayland / Linux)
> *Spring / React 관점 비유 포함*

- **핵심 개념 1 — `dnf mark user` (패키지 설치 사유 관리):**
  - `npm`/`Gradle`에서 직접 선언한 `dependencies`(User-installed)와 전이 의존성(Transitive dependency)의 차이와 같다. `plasma-desktop`을 지울 때 전이 의존성이었던 `tuned`나 `xdg-desktop-portal-kde`가 같이 GC(autoremove)되는 것을 막으려면, `dnf mark user`로 "직접 의존성"으로 승격시켜야 한다.
- **핵심 개념 2 — XDG Desktop Portal & D-Bus:**
  - **Spring의 인터페이스(Port) + 구현체(Adapter) 패턴**과 같다. Flatpak 앱(샌드박스)은 "파일을 열고 싶다(`FileChooser`)"고 D-Bus 인터페이스만 호출하고, 실제 UI 구현체는 `mango-portals.conf` 설정에 따라 `kde`, `gtk`, 또는 `termfilechooser`(`yazi`)로 갈아끼울 수 있다.
- **내 DE에 적용할 포인트:**
  - `rice-shell`이 `zbus`로 `org.freedesktop.Notifications`, `org.freedesktop.PolicyKit1.AuthenticationAgent`, `org.freedesktop.impl.portal.Settings` 어댑터를 직접 구현하면, 외부 앱 수정 없이도 시스템 전체 UI를 Liquid Glass로 통일할 수 있다.

## 5. 블로그 글감 포인트 & 다음 할 일
- **블로그 포인트:** *"Fedora KDE Spin에서 시작해 GTK/Qt 없는 나만의 Rust Wayland DE로 가는 아키텍처 설계기"* — `dnf mark user` 실전 방어 사례 + Build/Adopt/Isolate 경계표가 좋은 도입부가 됨.
- **Next:**
  - [ ] [[roadmap]] 3가지 아키텍처 결정 확정 (`rice-ui + taffy` 여부, 파일 선택기 전략, M0 vs M1 착수 지점)
  - [ ] M0 첫 작업 착수 (`greetd` 전환 또는 `yazi` + `termfilechooser` 검증)
