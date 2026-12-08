---
date: 2026-12-02
type: adr
id: ADR-001
status: proposed
milestone: M0
tags:
  - adr
  - architecture
  - wayland
  - gtk
  - qt
  - neuzot-de
blog_ready: draft
summary: "호스트·세션 런타임에서 GTK/Qt를 배제하고, 무거운 앱은 Flatpak으로 격리하며, 컴포지터는 MangoWC를 유지하는 DE 전략"
---

# ADR-001: Zero GTK/Qt 런타임 및 Build-Adopt-Isolate 경계 전략

## 1. 배경 (Context)
- Fedora 45 KDE Spin 위에서 MangoWC + Rust(`sctk` + `wgpu`) 기반 `rice-shell`로 전환하는 과정에서, 세션 내 `plasmalogin`(Qt6), `xdg-desktop-portal-kde`(Qt6), `xdg-desktop-portal-gtk`(GTK3), `xfce-polkit`(GTK3), `firefox-devedition`(호스트 GTK3) 등 이종 툴킷이 혼재되어 있었다.
- 최종 목표는 GTK/Qt에 의존하지 않는 나만의 Wayland DE(`rice-de`)를 개발하는 것이지만, 1인 개발자가 브라우저·터미널·컴포지터까지 모두 자작하는 것은 현실적이지 않다.

## 2. 고려한 선택지 (Options Considered)

| 선택지 | 장점 | 단점 / 리스크 |
|---|---|---|
| **A. 호스트 패키지 100% 즉시 삭제 + 풀스택 자작** | 이론상 완전한 순수성 | Firefox(GTK3 필수), `gstreamer`, `libdecor` 등 시스템 의존성 충돌; 컴포지터 자작 시 수개월~수년 소모 |
| **B. 세션 런타임 Zero GTK/Qt + Flatpak 격리 + MangoWC 유지 (채택안)** | 실행 프로세스 기준 GTK/Qt 0% 즉시 달성 가능; 핵심 DE 경험(Shell·D-Bus·Portal·UI 코어)에 집중 | 호스트에 일부 하위 라이브러리(`libdecor` 등) 잔존 가능 (추후 Minimal 클린 설치로 해결) |
| **C. 기존 Qt6/GTK 데몬 유지** | 개발 비용 최소 | 툴킷 이질감·메모리 오버헤드·DE 독립성 저하 |

## 3. 결정 (Decision)
- **선택:** **Option B (Build-Adopt-Isolate 전략)**
  - **Build:** `rice-shell`, `rice-ui`(+ `taffy`), `rice-input`, **`rice-portal` (`zbus` 기반 `FileChooser`/`Settings` 포털)**, `zbus` 기반 Freedesktop D-Bus 서버(알림/트레이/Polkit), `rice-lock`
  - **Adopt:** `mango` (컴포지터), `greetd` (DM), `xdg-desktop-portal-wlr`, `yazi`, `kitty`, `imv`/`swayimg`, `fcitx5` 코어
  - **Isolate:** 브라우저(Firefox/Brave), IDE(Zed), Obsidian, Steam 등 무거운 앱은 전부 **Flatpak**으로 격리

## 4. 결과 및 트레이드오프 (Consequences)
- **얻는 것:** 빠른 마일스톤 달성, Liquid Glass UX 일관성, 호스트 OS 경량화.
- **감수하는 것 / 보완책:**
  - `termfilechooser + yazi` 도입 시 마우스 중심 파일 탐색이 불편할 수 있음 → 필요 시 M3에서 `rice-ui` 기반 GUI `FileChooser` 직접 구현.
  - `greetd` 전환 후 GUI 비상 폴백 세션 없음 → TTY + `ho` git 워크트리 기반 복구 절차 유지.
- **관련 문서:** [[roadmap]]
