# 특정건축물 양성화 업무 처리 스킬

「특정건축물 정리에 관한 특별조치법」(법률 제21820호, 2026.12.17 시행, 신고기간 2028.6.16까지) 업무를 건축사사무소가 건축주 첫 연락부터 업무종료까지 처리하도록 돕는 Claude Code 플러그인입니다.

## 설치

Claude Code에서:

```
/plugin marketplace add LeonardNoh/yangseonghwa
/plugin install teukgeon@yangseonghwa
```

터미널에서는 `claude plugin marketplace add LeonardNoh/yangseonghwa` 다음 `claude plugin install teukgeon@yangseonghwa`.

비공개 저장소라면 설치하는 컴퓨터에 이 저장소를 읽을 수 있는 GitHub 인증(`gh auth login` 또는 git 자격 증명)이 있어야 합니다.

계약서 작성 스크립트는 Python 3와 `python-docx`가 필요합니다.

```
pip install python-docx
```

## 쓰는 법

설치 후 특정건축물 사건 이야기를 하면 스킬이 자동으로 쓰입니다. 직접 부르려면 `/teukgeon:case-work`를 입력합니다.

사건 기록(`사건기록.json`)과 사무소 정보(`사무소정보.json`)는 작업 폴더에 저장되며, 이 저장소에는 올라가지 않습니다.

## 업무 11단계

1 건축주 연락 · 2 상담 · 3 가능여부 검토 · 4 계약 · 5 현장조사·설계도서 · 6 접수 · 7 심의 · 8 조건부 사용승인 · 9 과태료 납부 · 10 사용승인 · 11 업무종료

현재 3단계(가능여부 판정·면적·예상 과태료)와 4단계(용역계약서 자동 작성)는 전용 스크립트가 있고, 나머지 단계는 법령 핵심정리 노트를 근거로 답합니다. 3단계 스크립트는 Python 표준 라이브러리만 씁니다.

## 구성

```
.claude-plugin/marketplace.json
plugins/teukgeon/
  .claude-plugin/plugin.json
  skills/case-work/
    SKILL.md                     단계 판별과 공통 원칙
    references/법령_핵심정리.md    법률·시행령·가이드·세움터 매뉴얼 요약 (2026.12.21 기준)
    references/가능여부검토.md     3단계 판정 트리, 면적·과태료 계산 기준
    references/지자체조례.json     지자체별 조례 기준(단독 165/330㎡, 주차장 완화)
    references/계약단계.md         4단계 계약 진행 순서
    scripts/가능여부검토.py        가능여부 판정·면적·과태료 계산, 검토서(.md)
    scripts/계약서작성.py          용역계약서(.docx) 작성기
    templates/                    사건기록·사무소정보 빈 양식
```

## 주의

이 스킬의 판단은 업무 보조용입니다. 최종 판단은 허가권자와 건축위원회의 결정, 해당 지자체 조례를 따릅니다.
