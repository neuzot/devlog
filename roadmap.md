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
- [ ] 앱 격리·대체: 호스트 Firefox → Flatpak, `dolphin` 대체, `Gwenview` → `swayimg`/`imv`
- [x] 호스트 잔여 Qt/GTK 패키지 1차 정리 (`xdg-desktop-portal-kde`, `dolphin`, `waybar`, `wofi`, `wlogout`, `quickshell` 등 40개, 90 MiB 제거, 2026-12-02) *(`plasma-login-manager`·`kwin-wayland`는 `greetd` 재부팅 검증 후, `xfce-polkit`은 M1 Polkit 구현 후 제거)*

### M1. 세션 감독 & Freedesktop 시스템 통합 (“정식 DE”의 골격)
- [x] `rice-autostart` bash `&` 실행 → `systemd --user` (`neuzot-session.target` + 6개 유닛) 전환 및 `systemd-analyze --user verify` 검증 완료 (2026-12-02)
- [x] `zbus` 기반 `org.freedesktop.PolicyKit1.AuthenticationAgent` (`neuzot-polkit` 구현, `polkitd` 등록 검증 및 `xfce-polkit` 대체, 2026-12-02)
- [x] `zbus` 기반 `org.freedesktop.Notifications` (`neuzot-notify` 구현 — `rice-shell.sock` Liquid Glass 토스트 연동 + 히스토리/DND, 2026-12-02)
- [x] `zbus` 기반 `org.kde.StatusNotifierWatcher` (`neuzot-tray` — Big Pickle 워커 + 하네스 루프 1호 산출물, 실앱 자동 등록 검증 완료, 2026-12-02)
- [x] `ext-idle-notify-v1` + `ext-session-lock-v1` 자체 잠금화면(`neuzot-lock`, 844 KiB, `neuzot-idle.service` 604 KiB) 및 `unix_chkpwd` 인증 완료 (2026-12-02) — **M1 100% 완료!**

### M2. 공용 UI 코어 추출 (`neuzot-ui`) & Cargo Workspace 통합
- [x] `neuzot` Cargo Workspace 모노레포 통합 (`crates/(proto, ui, input)` + `apps/(store, portal, polkit, notify, tray, lock)` 9개 크레이트, 0 warning, 26/26 테스트 통과, Clean-Cut 격리 규약 `ARCHITECTURE.md`, 2026-12-02) *(`rice-shell` → `apps/neuzot-shell` 합류 예정)*
- [ ] `neuzot-shell` 렌더러(`wgpu`, `liquid_glass.wgsl`, `glyphon`, 모달/팝오버)를 `neuzot-ui`로 추출
- [x] `taffy` (CSS Flexbox/Grid 레이아웃 엔진) + Liquid Glass 디자인 토큰 + 렌더 커맨드/히트 테스트 공용 크레이트 **`neuzot-ui`** 구축 (`neuzot/neuzot-ui`, 0 warning, 4/4 테스트 통과, 2026-12-02)

### M3. No-Filesystem 핵심 (`neuzot-store`) & Mercury UX 구현
- [x] **`neuzot-store` 프로토타입:** SQLite + FTS5 + N:M Space/Flow Mirroring + `org.neuzot.Store` D-Bus + CLI 구축 및 실데이터 `ingest`/`Search` E2E 통과 (`neuzot/neuzot-store`, 2026-12-02)
- [x] **`neuzot-portal` ↔ `neuzot-store` 연동:** `OpenFile` 시 기본 **No-FS Object / Space 뷰** (`Left`/`Right` Space 전환, 실시간 FTS5 검색, `Ctrl+F` POSIX 토글) + `SaveFile` 시 자동 객체 등록 완성 (2026-12-02)
- [ ] **Locus & Flows UI:** `neuzot-shell`에 자연어/명령 기반 **Locus 액션바**와 연속 모듈 워크플로우(**Flows**), 의도별 작업 공간(**Spaces**) 도입
- [ ] 통합 제어 센터 (PipeWire, 네트워크, 블루투스, 디스플레이, `neuzot-keymap`/QMK)

### M4. OS 레벨 확장 & 배포 패키징 (장기)
- [ ] Fedora Everything(Minimal) 또는 불변 이미지(OSTree/bootc) 기반 **`Neuzot 0S`** 부트스트랩/이미지 빌드
- [ ] *(선택)* FUSE 가상 뷰 또는 전용 스토리지 레이어로 OS 전역 No-Filesystem 추상화 심화
- [ ] *(선택)* `smithay` 기반 자체 Wayland 컴포지터(`neuzot-comp`) 검토
