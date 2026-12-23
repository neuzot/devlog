---
date: 2026-12-02
type: roadmap
tags:
  - roadmap
  - architecture
  - neuzot-0s
  - mercury-os
  - no-filesystem
blog_ready: draft
summary: "Neuzot 0S 마스터 로드맵 — Mercury OS 철학 기반 Zero GTK/Qt, No-Filesystem DE → OS 진화 계획"
---

# `Neuzot 0S` 마스터 로드맵

> **비전:** Mercury OS 철학(**Modules · Locus · Flows · Spaces**)을 반영한 **No-Filesystem, Zero GTK/Qt** 운영체제.
> 현재는 Linux/Wayland 위에서 Rust(`sctk` + `wgpu` + `glyphon`) 기반 데스크톱 환경으로 시작해, 점진적으로 **폴더 트리를 해체한 객체/의도 그래프 스토리지(`neuzot-store`)**와 **OS 레이어**로 확장한다.
>
> **핵심 ADR:** [[ADR-001-zero-gtk-qt-de-strategy]], [[ADR-002-neuzot-0s-naming-and-no-fs-vision]]

---

## 네이밍 컨벤션 (`neuzot-*`)
- **브랜드:** `Neuzot 0S`
- **바이너리 / 크레이트 접두사:** `neuzot-*` (`neuzot-portal`, `neuzot-shell`, `neuzot-ui`, `neuzot-store`, `neuzot-lock`, `neuzot-input`, `neuzot-keymap`)
- **D-Bus 네임스페이스:** `org.neuzot.*`
- **세션 타겟:** `neuzot-session.target`
- *(기존 `rice-*` 컴포넌트는 동작 안정성을 위해 유지하다가 M2 Cargo Workspace 통합 시 `neuzot-*`로 일괄 마이그레이션)*

---

## 타겟 아키텍처 (DE → No-FS OS)

| 레이어 | 전략 | 목표 구성요소 (Zero GTK / Zero Qt) |
|---|---|---|
| 1. Login / Lock | Adopt + Build | `greetd` (Rust DM) + `neuzot-lock` (`ext-session-lock-v1`) |
| 2. Session 감독 | Build | `systemd --user` (`neuzot-session.target`) |
| 3. Compositor | Adopt (패치) | `mango` (MangoWC) 유지·확장 *(자작 컴포지터는 장기 과제)* |
| 4. System Integration | Build | `neuzot-portal` (`zbus`: FileChooser/Settings) + D-Bus 데몬(알림·SNI·Polkit) |
| 5. **No-FS Object Layer** | **Build (핵심 차별화)** | **`neuzot-store`** (SQLite/메타데이터·의도·태그·Mirroring 그래프, POSIX 브리지) |
| 6. UI Core Library | Build | `neuzot-ui` (`sctk` + `wgpu` + `glyphon` + `taffy` + `neuzot-input`) |
| 7. Shell (Locus/Flows) | Build | `neuzot-shell` (현 `rice-shell` 진화: Locus 명령바, Modules, Flows, Spaces) |
| 8. Heavy Apps | Isolate | Firefox/Brave, Zed, Obsidian, Steam → Flatpak 샌드박스 격리 |

---

## 마일스톤

### M0. Zero GTK/Qt 런타임 달성 & `neuzot-portal` 착수
- [x] KDE Plasma 세션(`plasma-desktop`, `plasma-workspace`) 제거 및 필수 패키지 보호 (2026-12-02)
- [x] 개발일지 에이전트(`devlog-writer`) 및 `devlog` git worktree 구축 (2026-12-02)
- [x] DM 전환: `plasmalogin` → `greetd` (autologin + `tuigreet` 폴백) — 재부팅 검증 및 `plasma-login-manager` 제거(179 MiB) 완료 (2026-12-02)
- [x] 브랜드 및 철학 확정: **`Neuzot 0S`** (Mercury OS + No-Filesystem, [[ADR-002-neuzot-0s-naming-and-no-fs-vision]])
- [x] **자체 포털 개발 (`neuzot-portal`):** Rust + `zbus` 기반 `org.freedesktop.impl.portal.FileChooser` + `Settings` + 내장 TUI 피커 구현 및 E2E D-Bus 검증 완료 (2026-12-02)
- [x] 앱 격리·대체: `dolphin` 대체, `org.kde.gwenview` Flatpak 제거 완료 *(호스트 Firefox는 사용자 선택으로 유지, 2026-12-03 — **M0 100% 완료!**)*
- [x] 호스트 잔여 Qt/GTK 패키지 1차 정리 (`xdg-desktop-portal-kde`, `dolphin`, `waybar`, `wofi`, `wlogout`, `quickshell` 등 40개, 90 MiB 제거, 2026-12-02) *(`plasma-login-manager`·`kwin-wayland`는 `greetd` 재부팅 검증 후, `xfce-polkit`은 M1 Polkit 구현 후 제거)*

### M1. 세션 감독 & Freedesktop 시스템 통합 (“정식 DE”의 골격)
- [x] `rice-autostart` bash `&` 실행 → `systemd --user` (`neuzot-session.target` + 6개 유닛) 전환 및 `systemd-analyze --user verify` 검증 완료 (2026-12-02)
- [x] `zbus` 기반 `org.freedesktop.PolicyKit1.AuthenticationAgent` (`neuzot-polkit` 구현, `polkitd` 등록 검증 및 `xfce-polkit` 대체, `neuzot-ui` 기반 **Raycast Liquid Glass Wayland GUI 인증창** 승격 완료, 2026-12-03)
- [x] `zbus` 기반 `org.freedesktop.Notifications` (`neuzot-notify` 구현 — `rice-shell.sock` Liquid Glass 토스트 연동 + 히스토리/DND, 2026-12-02)
- [x] `zbus` 기반 `org.kde.StatusNotifierWatcher` (`neuzot-tray` — Big Pickle 워커 + 하네스 루프 1호 산출물, 실앱 자동 등록 검증 완료, 2026-12-02)
- [x] `ext-idle-notify-v1` + `ext-session-lock-v1` 자체 잠금화면(`neuzot-lock`, 844 KiB, `neuzot-idle.service` 604 KiB) 및 `unix_chkpwd` 인증 완료 (2026-12-02) — **M1 100% 완료!**

### M2. 공용 UI 코어 추출 (`neuzot-ui`) & Cargo Workspace 통합
- [x] `neuzot` Cargo Workspace 모노레포 통합 (`crates/(proto, ui, input)` + `apps/(shell, store, portal, polkit, notify, tray, lock)` 10개 크레이트, 0 warning, **107 passed / 0 failed**, Clean-Cut 격리 규약 `ARCHITECTURE.md`, 2026-12-02)
- [x] `neuzot-shell` 렌더러(`wgpu`, `liquid_glass.wgsl`, `glyphon`, `lucide` SVG 에셋/래스터라이저, `TextMeasurer`)를 `crates/neuzot-ui` (`glass-renderer` feature-gated)로 추출 및 `neuzot-shell` 소비 전환 완료 (10개 크레이트 0 warning, 115 passed, 2026-12-03 — **M2 100% 완료!**)
- [x] `taffy` (CSS Flexbox/Grid 레이아웃 엔진) + Liquid Glass 디자인 토큰 + 렌더 커맨드/히트 테스트 공용 크레이트 **`neuzot-ui`** 구축 (`neuzot/neuzot-ui`, 0 warning, 4/4 테스트 통과, 2026-12-02)

### M3. No-Filesystem 핵심 (`neuzot-store`) & Mercury UX 구현
- [x] **`neuzot-store` 프로토타입:** SQLite + FTS5 + N:M Space/Flow Mirroring + `org.neuzot.Store` D-Bus + CLI 구축 및 실데이터 `ingest`/`Search` E2E 통과 (`neuzot/neuzot-store`, 2026-12-02)
- [x] **`neuzot-portal` ↔ `neuzot-store` 연동:** `OpenFile` 시 기본 **No-FS Object / Space 뷰** (`Left`/`Right` Space 전환, 실시간 FTS5 검색, `Ctrl+F` POSIX 토글) + `SaveFile` 시 자동 객체 등록 완성 및 `neuzot-ui` 기반 **Raycast Liquid Glass Wayland GUI 피커**로 승격 (`NEUZOT_PORTAL_UI=tui` 폴백 유지, 2026-12-03)
- [x] **Locus & Spaces UI:** `neuzot-shell`에 Raycast 스타일 중앙 플로팅 **Omni-Locus · Spaces 팔레트** (`Super+Space`, `org.neuzot.Store` D-Bus 연동, `Ctrl+K` Action Panel, `Ctrl+M` Mirroring, `Ctrl+I` Inspector, `@`/`>`/`#` 접두사 필터) 구축 및 실화면 시각 검증 완료 (2026-12-03)
- [x] **통합 제어 센터:** `neuzot-shell` 내 Raycast 스타일 **Control Center** (`PipeWire` 오디오 출력/입력·볼륨, `NetworkManager`, `BlueZ`, `wlr-randr` 디스플레이 모드, Locus `>control` 및 `rice-shell ipc control` 연동) 구축 및 실화면 검증 완료 (2026-12-03)

### M4. OS 레벨 확장 & 배포 패키징 (장기)
- [x] Fedora Everything(Minimal) 또는 불변 이미지(OSTree/bootc) 기반 **`Neuzot 0S`** 부트스트랩/이미지 빌드 파이프라인 구축 (`os/Containerfile`, `os/rootfs/` 12개 시스템 유닛/세션 파일, `os/scripts/{build-image,build-disk,run-vm,verify-os}.sh`, 오프라인 하네스 20/20 통과, 2026-12-03)
- [x] *(선택)* FUSE 가상 뷰 또는 전용 스토리지 레이어로 OS 전역 No-Filesystem 추상화 심화 (`neuzot-store mount` — 순수 Rust `fuser` 기반 `fuse.neuzotfs` 읽기 전용 가상 Space 뷰, 심볼릭링크 0개, 실 마운트/파일 읽기 E2E 검증 완료, 2026-12-03)
- [ ] *(선택)* `smithay` 기반 자체 Wayland 컴포지터(`neuzot-comp`) 검토

## 후속 개발

- [ ] **Neuzot Connect 연결 상태 화면:** Drawer 수동 ON/OFF 표시와 별도로 Android 기기와 연결·미연결·오류 상태를 보여 준다. 파일 공유·원격 제어는 범위에서 제외한다.
