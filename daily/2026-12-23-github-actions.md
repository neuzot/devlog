---
date: 2026-12-23
type: daily
tags: [github-actions, neuzot-0s, bootc, podman, obsidian]
blog_ready: draft
summary: "Neuzot의 로컬 OS 빌드를 GitHub Actions에 연결하고, 개발일지에는 문서와 첨부 파일 검사를 붙였다. 이 글도 첫 PR에 넣어 문서를 추가할 때 검사가 다시 도는지 확인하기로 했다."
---

# Actions에 초록불이 켜지면 어디까지 끝난 걸까

Neuzot의 Actions 탭을 처음 열었을 때 보인 건 [Copilot이 브랜치에서 작업한 기록](https://github.com/neuzot/neuzot/actions/runs/50429178389) 한 건이었다. 분명 컨테이너로 OS를 빌드했는데, 그 기록은 어디에 있을까. 저장소에서 `os/Containerfile`을 따라가 보니 빌드 순서는 이미 두 개의 셸 스크립트에 들어 있었다. 그동안은 터미널에서 직접 다음 단계를 시작했다.

## PR은 통과했는데 디스크가 없다

[Neuzot PR #14](https://github.com/neuzot/neuzot/pull/14)에서 PR에서 할 일과 머지 뒤에 할 일을 나눴다. PR을 열면 세션 시작 과정과 이미지에 들어갈 파일을 검사하고, 릴리스 사전 검사 도구의 테스트 9개를 돌린다. [첫 PR 검사](https://github.com/neuzot/neuzot/actions/runs/51236669831)가 통과했을 때는 아직 내려받을 디스크가 없었다.

머지하고 나서야 [첫 main 빌드](https://github.com/neuzot/neuzot/actions/runs/51237903470)가 시작됐다. 여기서 신경 쓴 건 두 스크립트가 같은 이미지를 볼 수 있느냐였다. 디스크 변환기는 관리자 권한으로 Podman을 실행해 시스템의 컨테이너 저장소를 읽는다. 앞에서 일반 사용자로 빌드하면 같은 태그를 붙여도 저장소가 다르다. 그래서 첫 단계부터 `--rootful`을 줬다.

```bash
./os/scripts/build-image.sh --rootful
printf '[customizations]\n' > os/config.toml  # 일회용 Actions 러너에서만 실행
./os/scripts/build-disk.sh --type qcow2
```

두 명령 사이에 한 가지를 더 바꿨다. 로컬 QEMU 설정에는 테스트용 관리자 계정과 비밀번호가 들어 있다. 누구나 내려받을 수 있는 디스크에 그 계정을 그대로 넣을 수는 없었다. Actions 러너에서만 사용자 설정을 비우고 변환하도록 했다. 이 디스크로 로그인하려면 계정을 따로 준비해야 한다.

빌드가 끝나면 `qemu-img check`로 디스크 구조를 검사하고 QCOW2와 SHA-256 체크섬을 3일간 보관한다. 체크섬으로는 내려받은 파일이 같은지 확인할 수 있다. 부팅해서 로그인 화면까지 뜨는지는 별도로 시험해야 한다.

## 내 Obsidian에서만 보이는 그림

[18일 일지](2026-12-18-drawer-selection-git-diff-and-native-session.md)에는 드로어 스크린샷 두 장이 있다. 그림을 폴더에 복사하고 글만 커밋해도 내 화면에서는 둘 다 잘 보인다. 다른 사람이 저장소를 받았을 때 비로소 그림이 사라진다.

그래서 [개발일지 PR #1](https://github.com/neuzot/devlog/pull/1)의 검사기는 Git이 추적하는 파일 목록을 기준으로 링크를 찾는다. 일반 Markdown 링크와 이미지 경로, [[roadmap|로드맵]]처럼 제목을 바꿔 단 Obsidian 링크를 함께 읽는다. 일지의 날짜와 ADR 번호도 파일명과 대조한다.

기존 문서 12개는 모두 통과했다. 검사가 정말 실패하는지도 궁금해서 임시 복사본에서 스크린샷 하나를 지우고, 로드맵의 문서 유형을 바꾸고, 위키 링크와 일반 링크를 하나씩 깨뜨렸다. 예상한 오류 네 건이 모두 찍혔다.

[첫 문서 검사](https://github.com/neuzot/devlog/actions/runs/51238390316)가 끝난 뒤 이 글을 열세 번째 문서로 같은 PR에 추가했다. 위에서 18일 일지와 로드맵에 서로 다른 방식으로 링크를 건 것도 그 때문이다. 이 글을 푸시하면 두 경로가 GitHub의 깨끗한 작업 환경에서도 열리는지 다시 검사한다. 초안을 블로그에 공개하는 단계는 두지 않았다.
