---
date: 2026-12-20
type: daily
tags: ["neuzot-0s", "neuzot-comp", "troubleshooting"]
blog_ready: draft
summary: "빠른 클릭 직후 지연 도착하는 move/resize 요청으로 인터랙티브 그랩이 고착되던 버그를 Smithay PointerGrab과 버튼·시리얼 검증으로 수정하고 로컬 배포했다."
topic: neuzot-comp-interactive-grab-stuck
status: in-progress
branches: ["proj/neuzot"]
commits: []
---

# 빠른 클릭 직후 창 이동·리사이즈 그랩이 풀리지 않던 이유

<!-- scoped-fingerprint: 27de1c0096e6441ddc5fa569c8725a0435c6d7cdc8a93a703040861ac2fd6c46 -->

사용자 재현 보고에 따르면 타이틀바 등 드래그 영역에서 `press -> 1ms -> release` 순서로 짧게 클릭하면 버튼이 떼어진 상태에서 창이 커서에 계속 붙어 다니는 고착 현상이 2회 연속 100% 발생했다. 소스 확인 결과 원인이 두 지점에 맞물려 있었다.

1. `apps/neuzot-comp/src/handlers.rs`의 `XdgShellHandler::move_request`, `resize_request`가 Wayland `_seat`와 `_serial`을 검사하지 않고 무조건 `begin_interactive_move`, `begin_interactive_resize`를 호출했다. `apps/neuzot-comp/src/xwayland.rs`의 `XwmHandler::move_request`, `resize_request`도 `_button`을 무시했다.
2. `apps/neuzot-comp/src/backend/mod.rs`의 `handle_pointer_button_grab`이 `ButtonState::Released`를 가로채 조기 반환하고, `apps/neuzot-comp/src/backend/drm.rs`와 `apps/neuzot-comp/src/backend/winit.rs`가 `update_interactive_grab()` 시 `PointerHandle` 전달을 생략했다. 그 결과 버튼 해제 뒤 지연 도착한 요청이 `active_grab`을 걸면 다음 클릭 전까지 풀리지 않았고, 정상 드래그에서도 Smithay 내부 `ClickGrab`과 버튼 상태가 어긋나며 클라이언트에 `wl_pointer.leave`가 전달되지 않았다.

## 설계 변경 이유

처음 검토한 단순 시리얼 검사만으로는 XWayland(`_NET_WM_MOVERESIZE`는 Wayland 시리얼이 없음), `backend/mod.rs`의 릴리스 가로채기, 클라이언트 포인터 눌림 상태 잔존 문제를 함께 해결할 수 없었다. 따라서 인터랙티브 이동·리사이즈를 Smithay 0.7의 정식 `PointerGrab` 위로 올리고, 기존 레이아웃·세션·파괴 경로가 `PointerHandle` 뮤텍스 없이 참조하는 `active_grab`을 동기화 미러로 유지하는 하이브리드 구조를 채택했다. Smithay 0.7 `PointerHandle`이 그랩 콜백 외부에 눌린 버튼 목록을 공개하지 않으므로 컴포지터 상태에 `pressed_buttons`를 미러링했다.

## 변경 내용

변경은 `Projects/neuzot` 체크아웃의 `proj/neuzot` 브랜치(`HEAD` `271f62da689778b3d76e13ed1eac5ea5f075cc14`) 작업 트리에 미스테이징 상태로 남아 있다. 같은 작업 트리에 다른 작업의 미스테이징 변경도 공존하므로 이번 범위는 아래 경로로 한정한다.

- `apps/neuzot-comp/src/state.rs`: `InteractivePointerGrab`(`Focus::Clear`로 설치, `unset`에서 `get_pointer()` 미호출, 종료 시 `retile()` 이후 좌표로 포커스 복원), `pressed_buttons` 미러링, `validate_wayland_grab`, `validate_x11_grab`, 서브서피스 32홉 상한 `surface_belongs_to_toplevel`, `release_all_pointer_buttons_and_grabs`, `finish_destroyed_windows`의 고아 인터랙티브 그랩 해제, 결정적 프로토콜 회귀 테스트 5건 추가.
- `apps/neuzot-comp/src/handlers.rs`: `move_request`, `resize_request`에 `validate_wayland_grab` 적용, `XdgShellHandler::grab`에서 활성 인터랙티브 그랩 탈취 차단, `SessionLockHandler::lock`에서 버튼·그랩 일괄 해제.
- `apps/neuzot-comp/src/xwayland.rs`: X11 버튼 번호를 Linux evdev 코드로 변환하는 `x11_button_to_evdev`(휠 버튼 `4..=7` 거부)와 단위 테스트 추가, `move_request`, `resize_request`에 `validate_x11_grab` 적용.
- `apps/neuzot-comp/src/backend/mod.rs`, `apps/neuzot-comp/src/backend/drm.rs`, `apps/neuzot-comp/src/backend/winit.rs`: `handle_pointer_button`으로 통합해 모든 포인터 이벤트를 `PointerHandle`에 통과시키고, `Super+Left/Right`는 `pointer.button()` 전에 그랩 설치. DRM 장치별 버튼 레퍼런스 카운팅과 `DeviceRemoved` 합성 릴리스, `PauseSession` 및 `WinitEvent::Focus(false)` 정리 추가.
- `apps/neuzot-comp/src/ipc.rs`: Overview 진입 시 활성 인터랙티브 그랩 종료.
- `apps/neuzot-comp/Cargo.toml`, `Cargo.lock`: 이미 `Cargo.lock`에 존재하는 `wayland-client`, `wayland-protocols`를 `[dev-dependencies]`에 추가.

## 검증 및 배포 상태

- **단위·통합 테스트**: `cargo test --manifest-path Cargo.toml -p neuzot-comp` 통과. `neuzot-comp` 경고 0건, 단위 테스트 97 passed(신규 6건 포함: 빠른 press-release 후 지연 `move`/`resize` 거부, 정상 드래그 `leave`/`enter` 복원, 멀티버튼 코드 및 스테일 시리얼 거부, `Super+Left` 클릭 비누출, VT·포커스 상실·고아 그랩 정리, X11 버튼 매핑), 통합 테스트 1 passed(`tests/clipboard_startup.rs`).
- **릴리스 빌드 및 로컬 설치**: `cargo build --manifest-path Cargo.toml -p neuzot-comp --release` 성공 후 기존 바이너리 롤백 백업을 남기고 로컬 설치 경로에 원자적으로 교체했다.
- **재시작 및 헬스 체크**: `neuzot-comp ipc quit` 후 `greetd` 재시작으로 새 프로세스가 기동됐고, 설치본·릴리스 빌드·실행 프로세스 바이너리의 SHA-256 일치와 `neuzot-comp ipc status` 정상 응답(`ok: true`, XWayland `:0`)을 확인했다.
- **미확인·미실시**: 재시작된 실세션에서의 GUI 재현 최종 확인은 미확인이며, 격리 LAB 실행, Git 스테이징·커밋·푸시는 미실시다. 현재 작업 트리의 `apps/neuzot-comp/src/ipc.rs` 등 일부 파일에는 이후 다른 변경이 섞여 있을 수 있어 커밋 전 범위 확인이 필요하다.

## 다음 작업

- [ ] 실행 중인 세션에서 타이틀바 빠른 클릭(`press -> 1ms -> release`), 정상 드래그·스냅, `Super+클릭`, XWayland 창 드래그가 고착 없이 동작하는지 확인한다.
- [ ] `Projects/neuzot`(`proj/neuzot`)에서 이번 인터랙티브 그랩 수정 범위만 선별해 변경분을 검토하고 커밋 여부를 결정한다.
