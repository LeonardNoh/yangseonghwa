# 프로젝트 안내 (개발·유지보수용)

건축사사무소에서 쓰는 사용 방법은 [README.md](README.md)에 있습니다. 이 문서는 저장소 구성, 설치 경로, 스크립트, 버전 관리를 설명합니다.

「특정건축물 정리에 관한 특별조치법」(법률 제21820호, 2026.12.17 시행, 신고기간 2028.6.16까지) 업무를 건축사사무소가 건축주 첫 연락부터 업무종료까지 처리하도록 돕는 Claude Code 플러그인입니다.

## 설치

### Claude Code

```
/plugin marketplace add LeonardNoh/yangseonghwa
/plugin install teukgeon@yangseonghwa
```

터미널에서는 `claude plugin marketplace add LeonardNoh/yangseonghwa` 다음 `claude plugin install teukgeon@yangseonghwa`.

### OpenAI Codex (CLI)

```
codex plugin marketplace add LeonardNoh/yangseonghwa
codex plugin add teukgeon@yangseonghwa
```

Codex에서는 `$`를 입력해 case-work 스킬을 고르거나, 특정건축물 사건 이야기를 하면 스킬이 쓰입니다.

### ChatGPT 데스크톱 앱

OpenAI 문서에 따르면 ChatGPT 데스크톱 앱은 Codex와 같은 플러그인 마켓플레이스를 읽습니다. 위 Codex 명령으로 마켓플레이스를 추가한 뒤 앱을 다시 시작하고, Plugins Directory에서 `yangseonghwa`를 골라 `teukgeon`을 설치합니다. 채팅에서 `@`를 입력해 스킬을 고를 수 있습니다. (이 경로는 문서로만 확인했고 직접 시험하지는 않았습니다.)

### ChatGPT 웹·모바일

일반 계정에서 웹이나 모바일로 GitHub 플러그인을 바로 설치하는 방법은 확인되지 않았습니다. 기업(Enterprise) 관리자는 Admin > Plugins에서 GitHub 저장소를 가져올 수 있다고 문서에 나와 있습니다.

### 수동 설치 (Codex 등 Agent Skills 표준 도구)

`plugins/teukgeon/skills/case-work` 폴더를 통째로 `~/.agents/skills/case-work`(내 컴퓨터 전체) 또는 작업 폴더의 `.agents/skills/case-work`에 복사합니다.

### 공통 준비

계약서 작성 스크립트는 Python 3와 `python-docx`가 필요합니다.

```
pip install python-docx reportlab
```

## 쓰는 법

설치 후 특정건축물 사건 이야기를 하면 스킬이 자동으로 쓰입니다. 직접 부르려면 Claude Code에서는 `/teukgeon:case-work`, Codex에서는 `$`를 입력해 case-work를 고릅니다.

사건 기록(`사건기록.json`)과 사무소 정보(`사무소정보.json`)는 작업 폴더의 사건 폴더(`사건_<사건번호>/`)에 저장되며, 이 저장소에는 올라가지 않습니다.

## 업무 11단계

1 건축주 연락 · 2 상담 · 3 가능여부 검토 · 4 계약 · 5 현장조사·설계도서 · 6 접수 · 7 심의 · 8 조건부 사용승인 · 9 과태료 납부 · 10 사용승인 · 11 업무종료

v0.1.0은 11단계 전부에 단계별 진행 안내와 서류 문안(질문지, 안내 문자, 현장조사서 체크리스트, 세움터 입력 순서, 보완 회신서, 대장 확인표, 완료보고서)을 담았습니다. 전용 스크립트는 다섯 가지입니다.

- `사건폴더.py`: 상담을 시작할 때 사건 폴더를 만들고 사건기록, 상담카드, 용역계약서 빈 양식, 시행령 별지 제1호(신고서)·제2호(현장조사서) 공식 서식, 현장조사 의견작성표, 설계도서 목록, 신고서 입력값, 첨부서류 체크리스트, 단계별 문안을 한 번에 담습니다. `--갱신`으로 사건기록 값에 맞춰 다시 만듭니다
- `상담카드.py`: 상담 때 출력해 쓰는 A4 2쪽 질문지(PDF). 빈 카드는 [`templates/상담카드.pdf`](plugins/teukgeon/skills/case-work/templates/상담카드.pdf)로 바로 출력할 수 있고, 사건기록이 있으면 아는 값을 미리 채웁니다
- `사건현황.py`: 지금 단계, 할 일, 빠진 값, 법정 기한(신고 마감·심의 30일·사용승인 30일·조건부 1년·과태료 납부기한), 단계별 점검, 현장사진 목록
- `가능여부검토.py`: 3단계 판정 트리, 동별 면적 판정, 예상 과태료, 검토서
- `계약서작성.py`: 4단계 용역계약서(.docx)

`계약서작성.py`는 `python-docx`, `상담카드.py`는 `reportlab`이 필요하고, 나머지는 Python 표준 라이브러리만 씁니다. 변경 내역은 [CHANGELOG.md](CHANGELOG.md)에 있습니다.

## 버전과 배포

- 버전은 두 plugin.json의 `version`과 같은 이름의 git 태그(`v0.1.0` 등)로 구분합니다.
- 다음 버전 개발은 `release/vX.Y.Z` 브랜치에 PR로 모으고, 배포할 때 main에 합친 뒤 GitHub 릴리스(태그)를 만듭니다.
- 배포 전 `bash tests/smoke.sh`로 예시 사건을 돌려 확인합니다.
- 변경 내역은 [CHANGELOG.md](CHANGELOG.md)에 적습니다.

## 구성

```
.claude-plugin/marketplace.json   Claude Code용 마켓플레이스
.agents/plugins/marketplace.json  Codex·ChatGPT용 마켓플레이스
plugins/teukgeon/
  .claude-plugin/plugin.json      Claude Code용 정보
  plugin.json                     Codex·ChatGPT용 정보
  skills/case-work/
    SKILL.md                     단계 판별과 공통 원칙
    references/법령_핵심정리.md    법률·시행령·가이드·세움터 매뉴얼 요약 (2026.12.21 기준)
    references/연락상담단계.md     1·2단계 첫 질문, 안내 문자, 필요서류, 상담 결과 안내문
    references/가능여부검토.md     3단계 판정 트리, 면적·과태료 계산 기준
    references/지자체조례.json     지자체별 조례 기준(단독 165/330㎡, 주차장 완화)
    references/계약단계.md         4단계 계약 진행 순서
    references/현장조사접수단계.md 5·6단계 별지2 체크리스트, 세움터 입력 순서, 제출 전 점검
    references/심의승인종료단계.md 7~11단계 보완 회신, 사용승인 신청, 과태료, 대장 확인, 완료보고
    scripts/사건폴더.py            사건 폴더 개설·갱신(서류 일체)
    scripts/상담카드.py            상담카드 PDF (빈 카드 / 미리 채움)
    scripts/사건현황.py            단계·할 일·기한·점검·사진 목록
    scripts/가능여부검토.py        가능여부 판정·면적·과태료 계산, 검토서(.md)
    scripts/계약서작성.py          용역계약서(.docx) 작성기
    templates/                    사건기록·사무소정보 빈 양식, 출력용 빈 상담카드(상담카드.pdf), 용역계약서 빈 양식(계약서_빈양식.docx)
    templates/서식/               시행령 별지 제1호(신고서)·제2호(현장조사서) 서식 원본
    examples/                     검토 예시, 9단계까지 채운 진행 예시
README.md                         건축사사무소용 사용 매뉴얼
PROJECT.md                        이 문서
CHANGELOG.md                      변경 내역
tests/smoke.sh                    예시로 스크립트 전부 실행
```

## 주의

이 스킬의 판단은 업무 보조용입니다. 최종 판단은 허가권자와 건축위원회의 결정, 해당 지자체 조례를 따릅니다.
