---
date: 2026-12-03
type: daily
tags:
  - neuzot-0s
  - neuzot-ui
  - neuzot-shell
  - neuzot-portal
  - neuzot-polkit
  - neuzot-store
  - design-clone-inspector
  - git-flow
blog_ready: draft
summary: "야간 자율 개발 리포트 — 8축 디자인 클론 검수기, neuzot-ui sRGB GlassPalette·Spring 물리 통합, 전 화면 Raycast P1 보정, neuzot-store stats/doctor 구현"
---

# 2026-12-03 야간 자율 개발 로그 (Git-Flow 기능 분기)

## 1. 작업 요약
사용자 취침 중 **기능별 독립 브랜치(`feat/*`) → 테스트·검증 → `--no-ff` 머지(`proj/neuzot`)** 방식으로 5개 핵심 기능과 1개 검수 스킬 업그레이드를 완료했다. (모든 기능 브랜치는 추후 개별 확인·수정·리버트를 위해 유지됨.)

## 2. Git-Flow 기능 브랜치 목록 (`proj/neuzot`)

| 순서 | 브랜치명 | 커밋 | 핵심 내용 | 검증 결과 |
|---:|---|---|---|---|
| 1 | `feat/neuzot-ui-glass-palette` | `db8bb23` | `neuzot-ui::GlassPalette` + `linear_from_srgb_alpha()` 단일 진실 공급원(SSOT) 구축 (`Bgra8UnormSrgb` 감마 팽창 방지 단위 테스트 포함) | `neuzot-ui` 5/5 passed |
| 2 | `feat/shell-glass-palette-unification` | `f50a2b0` | `locus.rs`, `control_center.rs`, `translate_tab.rs`, `tr_popup.rs`의 하드코딩 알파 89줄 제거 및 `GlassPalette` 통합 | `neuzot-shell` 90/90 passed |
| 3 | `feat/portal-polkit-glass-palette` | `939d27c` | `neuzot-portal`, `neuzot-polkit`에 반투명 프로스티드 글래스(`0.78`) + 심리스 푸터 + 보정 알파 적용 | `portal` 8/8, `polkit` 4/4 passed |
| 4 | `feat/raycast-audit-p1-polish` | `bca0c00` | `design-clone-inspector` 실화면 검수에서 도출된 P1/P2 전량 수정 (`Translate` 6버튼 박스 공해 제거·Stop 버튼 톤 절제, `Control Center` 세로 막대 제거·Title Case 통일, `Portal` 세로 막대·우측 메타 알약 박스 제거, `Polkit` 배지/인풋 보더 미세 보정) | 102 passed, release 배포 |
| 5 | `feat/neuzot-ui-motion-springs` | `29c4ebe` | `crates/neuzot-ui/src/motion.rs` — 임계 감쇠 `Spring` (`RAYCAST_SNAPPY`/`GENTLE`/`LIST_FOCUS`), 프레임레이트 독립 `exp_decay`, `ease_out_cubic`/`expo` 물리 모듈 추가 | `neuzot-ui` 8/8 passed |
| 6 | `feat/neuzot-store-doctor-and-stats` | `142eb80` | `neuzot-store stats` 및 `neuzot-store doctor [--repair]` (유실 파일 탐지·FTS5 드리프트 검출 및 자동 재구축) 추가 및 배포 | `neuzot-store` 7/7 passed, 실 DB 정상(`25 objects`, `fts_desynced: false`) |

## 3. 도구 및 스킬 업그레이드 (`ho` / `ruukr`)
- **`design-clone-inspector` 8축 확장**: `SKILL.md`에 8번째 축(**애니메이션 & 모션 질감**)을 추가하고, `capture-motion.py` (`inspect-web` CDP 타이밍 추출 + `filmstrip` `grim -l 0` 고속 키프레임 시트·프레임간 RGB 델타 측정)를 구축했다.
- **`big-pickle` 무료 모델 폴백**: OpenCode 무료 모델 5종 자동 폴백 스크립트 커밋 완료.

## 4. `design-clone-inspector` 실화면 검수 결과
- **Polkit (`gui-prompt`)**: **PASS (93 / 100)** (0 P0, 0 P1)
- **Locus / AI Tab**: **PASS (92 / 100)** (0 P0, 0 P1)
- **Control Center**: 1차 **PASS (86 / 100)** → P1 2건 수정·배포 완료
- **Portal (`gui-picker`)**: 1차 **PASS (85 / 100)** → P1 2건 수정·배포 완료
- **Translate 탭**: 1차 **FAIL (79 / 100)** → P1 2건 수정·배포 완료
- *(참고: P1 수정 직후 2차 재캡처 시도 시 `neuzot-idle` 화면 잠금이 활성화되어 있어 잠금 우회 없이 보류됨 — 기상 후 잠금 해제 시 `Translate`·`Control Center`·`Portal` 3화면 재캡처만 돌리면 완료)*

## 5. 최종 통합 검증
- `cargo test --workspace`: **127 passed / 0 failed / 1 ignored / 0 warnings**
- `os/scripts/verify-os.sh`: **20 / 20 PASS**
- `systemd --user` 7개 핵심 서비스(`neuzot-shell`, `neuzot-store`, `neuzot-portal`, `neuzot-polkit`, `neuzot-notify`, `neuzot-tray`, `neuzot-idle`): **전원 `active`**
