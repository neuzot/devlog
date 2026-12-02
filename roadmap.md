---
date: 2026-12-02
type: roadmap
tags:
  - roadmap
  - architecture
  - rice-de
blog_ready: draft
summary: "나만의 Zero GTK/Qt Wayland DE(rice-de) 마스터 로드맵 (M0~M4)"
---

# `rice-de` 마스터 로드맵

> **비전:** Rust(`sctk` + `wgpu` + `glyphon`) 기반 Liquid Glass UI와 Wayland 네이티브 스택으로 GTK/Qt 의존성을 배제한 나만의 데스크톱 환경 구축.
> **핵심 아키텍처 결정:** [[ADR-001-zero-gtk-qt-de-strategy]]

---

## 타겟 7-Layer 아키텍처

| 레이어 | 전략 | 목표 구성요소 |
|---|---|---|
| 1. Login / Lock | Adopt + Build | `greetd` (Rust DM) + 자체 `ext-session-lock-v1` 잠금화면 |
| 2. Session 감독 | Build | `systemd --user` (`rice-session.target`) 기반 수명주기 관리 |
| 3. Compositor | Adopt (패치) | `mango` (MangoWC) 유지·확장 *(자작 컴포지터는 최후순위)* |
| 4. System Integration | Build | `zbus` D-Bus 서버: 알림, 트레이(SNI), Polkit, Settings/Idle 포털 |
| 5. UI Core Library | Build | `rice-ui` (`sctk` + `wgpu` + `glyphon` + `taffy` + `rice-input`) |
| 6. Desktop Shell & Core | Build + Adopt | `rice-shell` (패널·런처·OSD·제어센터) + `kitty`, `yazi`, `imv` |
| 7. Heavy Apps | Isolate | Firefox/Brave, Zed, Obsidian, Steam → Flatpak 샌드박스 격리 |

---

## 마일스톤

### M0. Zero GTK/Qt 런타임 달성 (기반 정리)
- [x] KDE Plasma 세션(`plasma-desktop`, `plasma-workspace`) 제거 및 필수 패키지 보호 (2026-12-02)
- [x] 개발일지 에이전트(`devlog-writer`) 및 `devlog` git worktree 구축 (2026-12-02)
- [x] DM 전환: `plasmalogin` → `greetd` (autologin + `tuigreet` 폴백) *(설정·서비스 전환 완료, 재부팅 검증 대기)*
- [ ] 파일 선택 포털 전환: `xdg-desktop-portal-kde/gtk` → **자체 개발 `rice-portal` (`zbus` 기반 `FileChooser`, 1단계 `kitty + yazi` 백엔드)**
- [ ] 앱 격리·대체: 호스트 Firefox → Flatpak, `dolphin` → `yazi`, `Gwenview` → `imv`/`swayimg`
- [ ] 호스트 잔여 Qt/GTK 패키지 대규모 정리 (`kwin-wayland`, `xfce-polkit`, `waybar`, `wofi`, `wlogout`, `quickshell` 등)

### M1. 세션 감독 & Freedesktop 시스템 통합 (“정식 DE”의 골격)
- [ ] `rice-autostart` bash `&` 실행 → `systemd --user` 유닛(`rice-session.target`) 전환
- [ ] `zbus` 기반 `org.freedesktop.Notifications` (알림 데몬 + 알림 센터)
- [ ] `zbus` 기반 `org.kde.StatusNotifierWatcher` (네이티브 시스템 트레이)
- [ ] `zbus` 기반 `org.freedesktop.PolicyKit1.AuthenticationAgent` (Liquid Glass 인증 팝업)
- [ ] `zbus` 기반 `org.freedesktop.impl.portal.Settings` (다크모드·강조색 브로드캐스트)
- [ ] `ext-idle-notify-v1` + `ext-session-lock-v1` 자체 잠금화면(`rice-lock`) & 절전 연동

### M2. 공용 UI 코어 추출 (`rice-ui` + Cargo Workspace)
- [ ] `rice-de` Cargo Workspace 구조화 (`rice-ui`, `rice-input`, `rice-dbus`, `rice-shell`, `rice-lock`, `rice-portal`)
- [ ] `rice-shell` 렌더러(`wgpu`, `liquid_glass.wgsl`, `glyphon`, 모달/팝오버)를 `rice-ui`로 추출
- [ ] `taffy` (CSS Flexbox/Grid 레이아웃 엔진) 도입으로 수동 좌표 계산 대체

### M3. 네이티브 DE 앱 & 자체 포털 고도화
- [ ] 통합 제어 센터 (PipeWire 오디오, 네트워크, 블루투스, 디스플레이/DDC, `rice-keymap`/QMK)
- [ ] 화면 캡처·주석·`cursor_ocr`·클립보드 히스토리 통합 오버레이
- [ ] *(선택)* `rice-portal`의 `FileChooser` 백엔드를 `yazi`에서 `rice-ui` 기반 Liquid Glass GUI로 확장/교체

### M4. 재현성 & 장기 진화
- [ ] Fedora Everything(Minimal) 기반 Zero GTK/Qt 원커맨드 부트스트랩 / 로컬 RPM 패키징
- [ ] *(선택)* `smithay` 기반 Rust 컴포지터 프로토타이핑 검토
