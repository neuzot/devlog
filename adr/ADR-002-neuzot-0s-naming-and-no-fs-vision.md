---
date: 2026-12-02
type: adr
id: ADR-002
status: accepted
milestone: M0
tags:
  - adr
  - architecture
  - neuzot-0s
  - mercury-os
  - no-filesystem
blog_ready: draft
summary: "프로젝트명을 rice에서 Neuzot 0S로 개명하고, Mercury OS 철학 기반 No-Filesystem OS 아키텍처를 채택"
---

# ADR-002: `Neuzot 0S` 네이밍 확정 및 Mercury OS 기반 No-Filesystem 아키텍처

## 1. 배경 (Context)
- 기존 `rice-*` 명칭은 Linux Ricing(테마/설정 커스터마이징) 단계에서 출발했으나, 목표가 **GTK/Qt 없는 자체 DE 개발을 거쳐 독자적인 OS로 확장**하는 방향으로 승격되었다.
- 특히 **Mercury OS**(`mercuryos.com/architecture`)의 핵심 철학인 **Modules, Locus, Flows, Spaces**와 **전통적인 디렉토리 트리(폴더 계층)를 해체하는 No-Filesystem 패러다임**을 최종 비전으로 삼기로 결정했다.

## 2. 결정 (Decision)

### 2.1. 브랜드 및 네이밍 컨벤션
- **공식 명칭:** **`Neuzot 0S`**
- **코드/바이너리/크레이트 접두사:** `neuzot-*` (`neuzot-portal`, `neuzot-store`, `neuzot-ui`, `neuzot-shell`, `neuzot-lock`, `neuzot-input`, `neuzot-keymap`)
- **D-Bus 네임스페이스:** `org.neuzot.*`
- **마이그레이션 전략:** 신규 컴포넌트(`neuzot-portal` 등)부터 즉시 `neuzot-*`를 적용하고, 현재 실사용 중인 `rice-*` 컴포넌트는 M2 Cargo Workspace 통합 시점에 안전하게 일괄 리네이밍한다.

### 2.2. No-Filesystem 구현 전략 (POSIX 호환 점진적 접근)
- Linux 커널의 물리 파일시스템을 당장 버리는 대신, **사용자 인터페이스와 스토리지 추상화 계층에서 폴더 트리를 완전히 숨기는 전략**을 채택한다:
  1. **1단계 (`neuzot-portal`):** `org.freedesktop.impl.portal.FileChooser`를 Rust(`zbus`)로 자체 개발하여, 기존 리눅스/Flatpak 앱의 파일 열기·저장 진입점을 우리가 완전히 통제한다.
  2. **2단계 (`neuzot-store`):** 객체 ID + 메타데이터 + 태그 + Space/Flow 관계(Mirroring)를 관리하는 그래프 스토어를 구축하고 `neuzot-portal`과 연결해, 폴더 탐색 없이 의도와 맥락으로 객체를 선택·저장하게 한다.
  3. **3단계 (`Neuzot 0S` 이미지):** `bootc`/OSTree 등 불변 리눅스 베이스 위에 `neuzot-*` 스택을 올려 독립 OS 배포판으로 확장한다.

## 3. 결과 및 트레이드오프 (Consequences)
- **얻는 것:** 단순 라이싱을 넘어 일관된 브랜드·네임스페이스·철학(Mercury OS + No-FS) 확보; 기존 POSIX/Flatpak 앱 생태계를 유지하면서도 No-FS UX를 즉시 실험·실사용 가능.
- **감수하는 것 / 보완책:** 개발자 도구(Git, Cargo, 터미널)는 POSIX 경로가 필수이므로, 터미널/IDE 워크플로우에서는 POSIX 경로를 그대로 쓰되 일반 사용자 객체·문서·미디어·Space 맥락에서 No-FS 추상화를 우선 적용한다.
- **관련 문서:** [[roadmap]], [[ADR-001-zero-gtk-qt-de-strategy]]
