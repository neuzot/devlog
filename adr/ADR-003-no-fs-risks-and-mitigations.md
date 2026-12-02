---
date: 2026-12-02
type: adr
id: ADR-003
status: accepted
milestone: M3
tags:
  - adr
  - architecture
  - risk-analysis
  - no-filesystem
  - neuzot-0s
blog_ready: ready
summary: "No-Filesystem(neuzot-store) 및 자작 DE 스택의 7대 핵심 리스크와 구조적 완화 전략"
---

# ADR-003: `Neuzot 0S` No-Filesystem 및 자작 DE 스택 리스크 분석·완화 전략

## 1. 배경 (Context)
- M0~M3-2를 통해 `greetd`, `neuzot-portal`, `neuzot-polkit`, `neuzot-notify`, `neuzot-tray`, `neuzot-lock`, `neuzot-ui`, `neuzot-store`까지 핵심 골격을 구축하고 실제 브라우저 `Ctrl+O`까지 No-FS 브리지를 연결했다.
- 과거 WinFS, BeFS, KDE Nepomuk 등 DB 기반 파일시스템 시도가 실패했던 원인과, 1인 자작 DE 운영 중 발생할 수 있는 장애 시나리오를 사전에 명문화하고 완화책을 아키텍처에 반영한다.

## 2. 식별된 리스크 및 완화 전략

### 2.1. No-Filesystem (`neuzot-store`) 4대 리스크
| 리스크 | 발생 시나리오 | 구조적 완화 전략 |
|---|---|---|
| **1. 데이터 드리프트 (유령 객체)** | 터미널 `mv`/`rm` 후 `store.db`에 옛 `backing_path` 잔존 → 포털에서 없는 경로 반환 | `inotify` 감시자 + 조회 시 `Path::exists()` 필터 + `neuzot-store gc` / inode 이동 추적 |
| **2. 분류 피로감 (Tagging Fatigue)** | 저장마다 수동 Space/태그 지정 요구 → 전부 `Inbox`에 쌓여 폴더보다 불편해짐 | **Zero-friction 자동 분류:** 현재 활성 Space 자동 귀속 + 출처 앱/MIME 기반 자동 태깅 |
| **3. 단일 장애점 (SPOF: `store.db`)** | `~/.local/state/neuzot/store.db` 손상 시 모든 Space·Mirroring·태그 관계 증발 | SQLite WAL 모드 + 주기적 JSON/DB 스냅샷 자동 백업 |
| **4. 개발자 코드 트리 충돌** | Git/Cargo 소스 파일은 상대경로·디렉토리 트리가 문법 자체임 | 코드 레포는 **프로젝트 루트 1개만 객체로 등록**, 내부 파일은 Zed/Git이 POSIX로 관리 |

### 2.2. 자작 DE 데몬 스택 3대 리스크
| 리스크 | 발생 시나리오 | 구조적 완화 전략 |
|---|---|---|
| **5. 보안·락아웃 장애** | `neuzot-lock`/`neuzot-polkit`/`greetd` 크래시 시 영구 잠금·로그인 불가 *(실제 `ext_session_lock_v1 error 3` 경험)* | 배포 전 자동 PTY/Wayland 스모크 테스트 하네스 필수 + TTY2(`Ctrl+Alt+F2`) 복구 루틴 유지 |
| **6. 1인 유지보수 부채** | 컴포넌트가 7개 이상 레포로 분산되어 Fedora/크레이트 업그레이드 시 비용 급증 | M2에서 **단일 Cargo Workspace**로 통합하여 `Cargo.lock`·공통 크레이트 일원화 |
| **7. 외부 앱 호환성 공백** | `Print`/`AppChooser` 등 미구현 포털, `neuzot-tray`의 `DBusMenu` 미구현 | 비핵심 포털은 점진적 대체, 핵심 사용 빈도 높은 인터페이스부터 우선 구현 |

## 3. 결정 (Decision)
- 다음 M3 고도화 시 **시각화보다 먼저 `neuzot-store`의 데이터 신뢰성(WAL + `exists()` 필터 + `gc` + 자동 스냅샷)과 활성 Space 자동 태깅**을 우선 구현한다.
- 모든 보안/인터랙티브 컴포넌트는 `cargo test`뿐 아니라 **실제 PTY/D-Bus 스모크 테스트 하네스** 통과를 배포 조건으로 고정한다.

## 4. 관련 문서
- [[roadmap]], [[ADR-001-zero-gtk-qt-de-strategy]], [[ADR-002-neuzot-0s-naming-and-no-fs-vision]]
