---
date: 2026-12-25
type: daily
tags: ["neuzot-0s", "neuzot-drawer", "neuzot-comp", "keyboard", "xremap"]
blog_ready: draft
summary: "F14를 누른 채 T를 치면 사라진 실행 파일을 부르던 경로를 발견했다. 드로어와 컴포지터가 단축키를 같은 규칙으로 읽도록 고치고, 키보드 탭에서 키 하나의 펌웨어 코드와 xremap 규칙, 데스크톱 동작을 함께 볼 수 있게 했다."
topic: keyboard-input-routes
status: done
branches: ["proj/neuzot"]
commits: ["6fbc941a8f5d56ac9a6542bc6d29e36c67ae4614", "d813c8e787191afaddca5f4fa9ee341550d7fd35", "452f15882c062c783fa1cb7e8e061293f5a06082"]
---

# F14를 누른 채 T를 치면 터미널은 누가 열까?

단축키를 한 곳에서 관리하도록 고쳤더니 Git에 변경 파일이 33개 찍혔다. 다음에 키 하나를 바꾸려면 또 33개를 읽어야 하나?

설정에서 터미널을 여는 조합을 찾았다. `Super+T`였다. 그런데 왼쪽 스페이스를 누른 채 T를 치는 동작은 어디에 있을까. 그 조합을 따라가 보니 xremap이 이미 사라진 실행 파일을 직접 부르고 있었다. `keybinds.json`에서 아무리 터미널 단축키를 바꿔도 이 조합에는 닿지 않았다.

## 키 하나를 세 곳에서 읽기

GMK70의 왼쪽 스페이스를 예로 들면, 오늘 고친 뒤의 설정은 이렇게 이어진다.

| 시스템 › 키보드 | 설정에서 읽은 내용 | 여기서 바꿀 수 있는 것 |
| --- | --- | --- |
| 펌웨어 | VIA 캐시에서 읽은 키코드 `0x0069`는 `F14`다. | 이 물리 키가 어떤 코드를 보낼지 |
| Linux 입력 | xremap은 F14를 길게 누르면 가상 보조키 F23으로 취급한다. `F23+T`를 `Super+T`로 바꾼다. | 짧게 누를 때와 다른 키를 함께 누를 때의 차이 |
| 데스크톱 | Neuzot의 `keybinds.json`에서 `Super+T`에 연결된 명령은 `spawn-terminal`이다. | 해당 조합으로 어떤 프로그램을 열지 |

터미널을 열 때 T 대신 다른 키를 쓰고 싶다면 xremap의 입력 쪽을 고치면 된다. 반대로 `Super+T`에 연결된 명령을 바꾸면 그 조합을 보내는 두 입력 경로가 함께 바뀐다.

xremap은 Linux 사용자 공간에서 동작한다. 이 줄을 ‘커널’로 표시하면 다음에 설정을 고칠 때 엉뚱한 곳부터 찾게 된다.

## 18개 중 세 개를 남긴 이유

F14를 길게 누르는 조합 중에서 실행 파일이 사라진 항목은 18개였다. 그중 **동작이 하나씩 정확하게 대응하는 15개**만 기존 데스크톱 단축키로 연결했다. 터미널 열기, 위아래 창 포커스, 이전·다음 작업공간, 플로팅 전환, 작업공간 1~6 선택, 레이아웃 세 가지다.

특히 Enter가 문제였다. 설정에 남은 설명에는 전체화면 전환과 중앙 타일 승격이 함께 적혀 있었다. 이름이 비슷한 ‘전체화면 전환’에 연결하면 두 번째 동작이 사라진다. 그래서 Enter와 가로·세로 배치를 담당하던 `-`, `=`는 원래 설정을 남겼다. **세 조합은 여전히 실행 대상이 없다.**

개인 설정은 이 컴퓨터에만 뒀다. xremap 설정 파일 12개를 함께 검사하고, 실행 중인 서비스가 재시작 없이 설정을 다시 읽은 기록을 확인했다. 기존 데스크톱 단축키 파일은 바뀌지 않았다.

## 같은 파일을 읽어도 목록이 달랐다

컴포지터는 실행할 수 없는 명령을 건너뛰는데 드로어에는 그 항목이 단축키로 보일 수 있었다. 두 프로그램이 같은 JSON을 각자 해석했기 때문이다.

[33개 파일을 바꾼 커밋](https://github.com/neuzot/neuzot/commit/d813c8e787191afaddca5f4fa9ee341550d7fd35)에서 [단축키를 읽는 규칙](https://github.com/neuzot/neuzot/blob/d813c8e787191afaddca5f4fa9ee341550d7fd35/crates/neuzot-input/src/shortcuts.rs#L145-L180)과 [명령 문법](https://github.com/neuzot/neuzot/blob/d813c8e787191afaddca5f4fa9ee341550d7fd35/crates/neuzot-proto/src/command.rs#L102)을 공유하도록 바꿨다. 보조키 순서만 다른 중복 조합은 처음 유효한 항목을 쓴다. 저장 도중 JSON이 깨지면 마지막 정상 설정을 유지하고, 파일을 지우면 개인 단축키를 해제한다.

로그인할 때 예전 생성기의 대기 파일로 개인 설정을 교체하던 코드도 걷어냈다. [생성기를 삭제할 때](https://github.com/neuzot/neuzot/commit/6fbc941a8f5d56ac9a6542bc6d29e36c67ae4614) 마지막으로 남은 호출처는 텍스트 추출기 테스트였다. 그 테스트는 임시 프로필에 `Ctrl+Space`와 `Ctrl+Shift+Space` 두 조합만 있으면 됐다.

## 다음에는 키 그림에서 원본을 찾는다

키보드 그림을 그리던 함수 이름은 [`draw_term_tab`](https://github.com/neuzot/neuzot/blob/d813c8e787191afaddca5f4fa9ee341550d7fd35/apps/neuzot-drawer/src/ui/term.rs#L62)였다. 시스템 탭이 그 함수를 호출하고, 함수 안에서는 기기 이름을 확인해 GMK70의 노브를 그리거나 Corne의 각인을 바꿨다.

이번에 그림을 [시스템 › 키보드 전용 화면](https://github.com/neuzot/neuzot/blob/452f15882c062c783fa1cb7e8e061293f5a06082/apps/neuzot-drawer/src/ui/system_tab/keyboard.rs)으로 옮겼다. [기기별 어댑터](https://github.com/neuzot/neuzot/blob/452f15882c062c783fa1cb7e8e061293f5a06082/apps/neuzot-drawer/src/services/qmk_service/adapter.rs)는 GMK70의 노브, M0110의 분할 백스페이스와 키 너비, Corne의 한글 각인을 구분한다. 화면에 똑같이 ‘Alt’라고 적혀 있어도 [입력 경로를 찾을 때](https://github.com/neuzot/neuzot/blob/452f15882c062c783fa1cb7e8e061293f5a06082/apps/neuzot-drawer/src/services/keyboard_mapping.rs#L340)는 원래 키코드를 사용한다.

이제 키 그림에서 T를 클릭하면 관련 조합을 화살표로 넘겨 볼 수 있다. 각 줄의 복사 버튼을 누르면 해당 설정 경로가 복사된다. 한 번 더 T를 클릭하면 전체 요약으로 돌아온다. 앱과 기기에 따라 달라지는 규칙은 조건을 표시한다. 이 화면에서 알 수 있는 범위는 설정상 가능한 경로까지다. 실제 키 입력이나 활성 앱을 기록하지 않는다.

## 오늘 확인한 범위

[어제](2026-12-24-worktrees-cargo-and-local-deploys.md)는 파일을 교체한 뒤에도 이전 프로그램이 실행 중인 경우를 봤다. 오늘은 [키보드 탭을 옮긴 커밋](https://github.com/neuzot/neuzot/commit/452f15882c062c783fa1cb7e8e061293f5a06082)에서 드로어만 릴리스 빌드해 설치했다. 드로어 테스트 479개가 통과했고 개인 사용 기록을 읽는 테스트 1개는 제외했다. Clippy도 통과했다.

빌드 결과와 설치본의 해시가 일치했고 직전 설치본도 롤백용으로 남았다. 드로어를 다시 시작하고 키보드 탭을 열었다. 새 프로세스에 창 상태를 묻자 `focused`라는 응답이 돌아왔다. 실행 중인 프로세스의 파일은 접근 권한 때문에 직접 해시를 비교하지 못했다. 컴포지터와 로그인 스크립트는 이번 배포에서 교체하지 않았다. 15개 조합은 설정을 대조했고, 물리 키를 하나씩 눌러 보지는 않았다.
