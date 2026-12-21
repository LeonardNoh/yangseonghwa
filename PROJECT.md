# 프로젝트 안내 (개발·유지보수용)

건축사사무소에서 쓰는 사용 방법은 [README.md](README.md)에 있습니다. 이 문서는 저장소 구성, 설치 경로, 스크립트, 버전 관리를 설명합니다.

「특정건축물 정리에 관한 특별조치법」(법률 제21820호, 2026.12.17 시행, 신고기간 2028.6.16까지) 업무를 건축사사무소가 건축주 첫 연락부터 업무종료까지 처리하도록 돕는 Claude·ChatGPT 스킬(웹·앱 업로드용 zip, Claude Code·Codex 플러그인)입니다.

## 설치

사용자 대부분은 웹·앱에서 씁니다. 웹·앱 설치는 [README.md](README.md) 1장에 있고, 아래는 터미널 도구용입니다.

### 웹·앱 (claude.ai, ChatGPT)

claude.ai는 플러그인 → 추가 → 마켓플레이스 추가 → 저장소에서 추가에 `LeonardNoh/yangseonghwa`를 넣으면 main의 `.claude-plugin/marketplace.json`을 읽어 설치하고, 자동 동기화를 켜 두면 main이 바뀔 때 따라갑니다. 그래서 main에는 배포한 버전만 합칩니다.


릴리스에 붙는 `yangseonghwa.zip`(버전 없는 이름, 같은 파일이 `yangseonghwa-v<버전>.zip`으로도 붙음)을 올립니다. README의 받기 링크는 `https://github.com/LeonardNoh/yangseonghwa/releases/latest/download/yangseonghwa.zip`라서 새 릴리스를 게시하면 자동으로 새 파일을 가리킵니다. zip은 `python3 tools/build_web_zip.py`로 만들고, 릴리스를 게시하면 `.github/workflows/release-web-zip.yml`이 자동으로 만들어 붙입니다(수동 실행: Actions → 웹·앱 업로드 파일 붙이기 → 태그 입력). zip 맨 위에 `yangseonghwa/` 폴더 하나가 있어야 claude.ai가 스킬로 인식합니다.

웹·앱 환경 차이와 대응:

| 환경 제약 | 대응 |
|---|---|
| 대화가 끝나면 작업 공간 파일이 사라짐, 사용자 폴더에 못 씀 | 프로젝트 하나를 `프로젝트_<번호>.zip` 하나로 주고받음 (`프로젝트묶음.py`, `프로젝트폴더.py --zip`) |
| 한글 글꼴이 없을 수 있음 | 나눔고딕(SIL OFL 1.1)을 `templates/글꼴/`에 넣고 상담카드가 먼저 씀 |
| 패키지가 없거나 인터넷이 막힐 수 있음 | SKILL.md가 `pip install`을 한 번 시도하고, 실패하면 빈 양식을 건넴 |
| ChatGPT 개인 요금제는 스킬 업로드 불가 | 프로젝트에 zip을 올리고 `web/ChatGPT_프로젝트_지침.txt`를 지침에 붙여 넣음 (시험 전) |

### Claude Code

> v0.1.0을 `teukgeon`이라는 이름으로 설치했다면 이름이 바뀌어 자동 업데이트되지 않습니다. `/plugin uninstall teukgeon@yangseonghwa`로 지운 뒤 아래처럼 다시 설치하세요(Codex는 `codex plugin remove teukgeon@yangseonghwa`).

```
/plugin marketplace add LeonardNoh/yangseonghwa
/plugin install yangseonghwa@yangseonghwa
```

터미널에서는 `claude plugin marketplace add LeonardNoh/yangseonghwa` 다음 `claude plugin install yangseonghwa@yangseonghwa`.

### OpenAI Codex (CLI)

```
codex plugin marketplace add LeonardNoh/yangseonghwa
codex plugin add yangseonghwa@yangseonghwa
```

Codex에서는 `$`를 입력해 yangseonghwa 스킬을 고르거나, 특정건축물 프로젝트 이야기를 하면 스킬이 쓰입니다.

### ChatGPT 데스크톱 앱

OpenAI 문서에 따르면 ChatGPT 데스크톱 앱은 Codex와 같은 플러그인 마켓플레이스를 읽습니다. 위 Codex 명령으로 마켓플레이스를 추가한 뒤 앱을 다시 시작하고, Plugins Directory에서 `yangseonghwa`를 골라 `yangseonghwa`을 설치합니다. 채팅에서 `@`를 입력해 스킬을 고를 수 있습니다. (이 경로는 문서로만 확인했고 직접 시험하지는 않았습니다.)

### ChatGPT 워크스페이스(Business·Enterprise·Edu)

관리자가 Admin → Plugins → Add → Import marketplace에서 `https://github.com/LeonardNoh/yangseonghwa`를 가져옵니다(경로·브랜치 비움). OpenAI 문서상 `.agents/plugins/marketplace.json`, `.claude-plugin/marketplace.json`을 읽고 하루 한 번 동기화하며 "Sync now"로 즉시 맞출 수 있습니다. 관리자가 설치 정책(Installed/Available)을 정하면 멤버가 Plugins에서 설치합니다. main 브랜치만 읽으므로 릴리스된 버전만 보입니다. (문서로만 확인, 미시험)

### ChatGPT 웹·모바일

일반 계정에서 웹이나 모바일로 GitHub 플러그인을 바로 설치하는 방법은 확인되지 않았습니다. 기업(Enterprise) 관리자는 Admin > Plugins에서 GitHub 저장소를 가져올 수 있다고 문서에 나와 있습니다.

### 수동 설치 (Codex 등 Agent Skills 표준 도구)

`plugins/yangseonghwa/skills/yangseonghwa` 폴더를 통째로 `~/.agents/skills/yangseonghwa`(내 컴퓨터 전체) 또는 작업 폴더의 `.agents/skills/yangseonghwa`에 복사합니다.

### 공통 준비

계약서 작성 스크립트는 Python 3와 `python-docx`가 필요합니다.

```
pip install python-docx reportlab
```

## 쓰는 법

설치 후 특정건축물 프로젝트 이야기를 하면 스킬이 자동으로 쓰입니다. 직접 부르려면 Claude Code에서는 `/yangseonghwa:yangseonghwa`, Codex에서는 `$`를 입력해 yangseonghwa를 고릅니다.

프로젝트 기록(`프로젝트기록.json`)과 사무소 정보(`사무소정보.json`)는 작업 폴더의 프로젝트 폴더(`프로젝트_<프로젝트번호>/`)에 저장되며, 이 저장소에는 올라가지 않습니다.

## 업무 11단계

1 건축주 연락 · 2 상담 · 3 가능여부 검토 · 4 계약 · 5 현장조사·설계도서 · 6 접수 · 7 심의 · 8 조건부 사용승인 · 9 과태료 납부 · 10 사용승인 · 11 업무종료

v0.1.0은 11단계 전부에 단계별 진행 안내와 서류 문안(질문지, 안내 문자, 현장조사서 체크리스트, 세움터 입력 순서, 보완 회신서, 대장 확인표, 완료보고서)을 담았습니다. 전용 스크립트는 일곱 가지입니다.

- `조례확인.py`: 지역별 조례(단독주택 상한, 주차장 완화) 찾기, 조사 기준일·웹 검색어·구청 확인 안내, 새로 확인한 값을 프로젝트기록에 남기기
- `프로젝트묶음.py`: 프로젝트 폴더 ↔ `프로젝트_<번호>.zip` 묶기·풀기(웹·앱에서 프로젝트를 대화 사이에 이어 가는 방법)
- `프로젝트폴더.py`: 상담을 시작할 때 프로젝트 폴더를 만들고 프로젝트기록, 상담카드, 용역계약서 빈 양식, 시행령 별지 제1호(신고서)·제2호(현장조사서) 공식 서식, 현장조사 의견작성표, 설계도서 목록, 신고서 입력값, 첨부서류 체크리스트, 단계별 문안을 한 번에 담습니다. `--갱신`으로 프로젝트기록 값에 맞춰 다시 만듭니다
- `상담카드.py`: 상담 때 출력해 쓰는 A4 2쪽 질문지(PDF). 빈 카드는 [`templates/상담카드.pdf`](plugins/yangseonghwa/skills/yangseonghwa/templates/상담카드.pdf)로 바로 출력할 수 있고, 프로젝트기록이 있으면 아는 값을 미리 채웁니다
- `프로젝트현황.py`: 지금 단계, 할 일, 빠진 값, 법정 기한(신고 마감·심의 30일·사용승인 30일·조건부 1년·과태료 납부기한), 단계별 점검, 현장사진 목록
- `가능여부검토.py`: 3단계 판정 트리, 동별 면적 판정, 예상 과태료, 검토서
- `계약서작성.py`: 4단계 용역계약서(.docx)

`계약서작성.py`는 `python-docx`, `상담카드.py`는 `reportlab`이 필요하고, 나머지는 Python 표준 라이브러리만 씁니다. 변경 내역은 [CHANGELOG.md](CHANGELOG.md)에 있습니다.

## 버전과 배포

- 버전은 두 plugin.json의 `version`과 같은 이름의 git 태그(`v0.1.0` 등)로 구분합니다.
- 다음 버전 개발은 `release/vX.Y.Z` 브랜치에 PR로 모으고, 배포할 때 main에 합친 뒤 GitHub 릴리스(태그)를 만듭니다.
- 릴리스를 게시하면 GitHub Actions가 웹·앱 업로드용 zip과 ChatGPT 프로젝트 지침을 릴리스에 붙입니다.
- 배포 전 `bash tests/smoke.sh`로 예시 프로젝트를 돌려 확인합니다.
- 변경 내역은 [CHANGELOG.md](CHANGELOG.md)에 적습니다.

## 구성

```
.claude-plugin/marketplace.json   Claude Code용 마켓플레이스
.agents/plugins/marketplace.json  Codex·ChatGPT용 마켓플레이스
plugins/yangseonghwa/
  .claude-plugin/plugin.json      Claude Code용 정보
  plugin.json                     Codex·ChatGPT용 정보
  skills/yangseonghwa/
    SKILL.md                     단계 판별과 공통 원칙
    references/법령_핵심정리.md    법률·시행령·가이드·세움터 매뉴얼 요약 (2026.12.21 기준)
    references/연락상담단계.md     1·2단계 첫 질문, 안내 문자, 필요서류, 상담 결과 안내문
    references/가능여부검토.md     3단계 판정 트리, 면적·과태료 계산 기준
    references/지자체조례.json     지자체별 조례 기준(단독 165/330㎡, 주차장 완화)
    references/계약단계.md         4단계 계약 진행 순서
    references/현장조사접수단계.md 5·6단계 별지2 체크리스트, 세움터 입력 순서, 제출 전 점검
    references/심의승인종료단계.md 7~11단계 보완 회신, 사용승인 신청, 과태료, 대장 확인, 완료보고
    scripts/프로젝트폴더.py            프로젝트 폴더 개설·갱신(서류 일체), --zip으로 프로젝트 zip
    scripts/조례확인.py            지역별 조례 확인
    scripts/프로젝트묶음.py            프로젝트 zip 풀기·묶기
    scripts/상담카드.py            상담카드 PDF (빈 카드 / 미리 채움)
    scripts/프로젝트현황.py            단계·할 일·기한·점검·사진 목록
    scripts/가능여부검토.py        가능여부 판정·면적·과태료 계산, 검토서(.md)
    scripts/계약서작성.py          용역계약서(.docx) 작성기
    templates/                    프로젝트기록·사무소정보 빈 양식, 출력용 빈 상담카드(상담카드.pdf), 용역계약서 빈 양식(계약서_빈양식.docx)
    templates/글꼴/               나눔고딕 보통·굵게(SIL OFL 1.1, 원본 그대로)
    templates/서식/               시행령 별지 제1호(신고서)·제2호(현장조사서) 서식 원본
tests/fixtures/                   시험용 가상 예시(스킬 zip에는 안 들어감)
tools/build_web_zip.py            웹·앱 업로드용 스킬 zip 만들기
web/ChatGPT_프로젝트_지침.txt      ChatGPT 프로젝트 지침에 붙여 넣을 글
.github/workflows/release-web-zip.yml  릴리스에 업로드 파일 붙이기
docs/images/                      README 화면 캡처(2026.12 claude.ai·ChatGPT PC 웹)
README.md                         건축사사무소용 사용 매뉴얼
PROJECT.md                        이 문서
CHANGELOG.md                      변경 내역
tests/smoke.sh                    예시로 스크립트 전부 실행
```

## 주의

이 스킬의 판단은 업무 보조용입니다. 최종 판단은 허가권자와 건축위원회의 결정, 해당 지자체 조례를 따릅니다.
