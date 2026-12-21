#!/usr/bin/env python3
"""특정건축물 프로젝트 현황: 지금 단계, 다음 할 일, 법정 기한, 단계별 점검

사용법:
  python3 프로젝트현황.py <프로젝트기록.json> [--today YYYY-MM-DD] [--md 현황.md]
  python3 프로젝트현황.py <프로젝트기록.json> --점검 <단계번호>     # 그 단계를 마치기 전 자동 점검
  python3 프로젝트현황.py <프로젝트기록.json> --사진목록            # 5단계 현장사진 촬영 목록
  python3 프로젝트현황.py <프로젝트기록.json> --단계 <번호> --write  # 프로젝트기록의 단계를 바꿈

- 결과는 JSON으로 출력한다. 사람에게 보여 줄 때는 --md로 현황표를 만든다.
- 표준 라이브러리만 쓴다.

근거: 「특정건축물 정리에 관한 특별조치법」(법률 제21820호) 제6조·부칙 제2조·제3조, 시행령 제8조.
상세는 references/법령_핵심정리.md, 단계별 진행은 references/의 단계 파일.
"""
import argparse
import json
import os
import sys
from datetime import date, timedelta

신고기간_만료 = date(2028, 6, 16)   # 부칙 제2조·제3조
완공_기준일 = date(2023, 12, 31)     # 법 제3조①

단계명 = {
    1: "건축주 연락", 2: "상담", 3: "가능여부 검토", 4: "계약", 5: "현장조사·설계도서", 6: "접수",
    7: "심의", 8: "조건부 사용승인", 9: "과태료 납부", 10: "사용승인", 11: "업무종료",
}

참고 = {
    1: "references/연락상담단계.md", 2: "references/연락상담단계.md", 3: "references/가능여부검토.md",
    4: "references/계약단계.md", 5: "references/현장조사접수단계.md", 6: "references/현장조사접수단계.md",
    7: "references/심의승인종료단계.md", 8: "references/심의승인종료단계.md", 9: "references/심의승인종료단계.md",
    10: "references/심의승인종료단계.md", 11: "references/심의승인종료단계.md",
}

할일 = {
    1: ["첫 질문 10개 중 들은 것 기록(건축물.대지위치, 검토.지자체 먼저)", "신고기간 안내 문자 발송", "상담 날짜 잡기"],
    2: ["빈 질문 채우고 건축물대장·토지대장·토지이음 확인", "가능여부검토.py로 예비 판정", "건축주 설명과 상담 결과 안내문 발송"],
    3: ["가능여부검토.py --md 검토서 --write", "확인필요 항목 해소", "불가면 계약 전에 사유 설명"],
    4: ["계약서작성.py --check로 빈칸 확인", "계약서(.docx) 작성·서명", "계약.계약일·계약금액 기록"],
    5: ["--사진목록으로 촬영 목록 출력", "현장 실측 후 검토.동[].층별 수정, 가능여부검토.py 재실행", "현장조사서(별지2)·설계도서 4종 작성", "완공 입증자료 묶음"],
    6: ["--점검 6 통과", "세움터 입력(위반구분 저장 후 수정 불가)", "일정.신고일·접수.접수번호 기록"],
    7: ["심의일 확인(신고일부터 30일 안)", "보완 요구 오면 보완 회신서", "사용승인 대상 확정 통지 받기"],
    8: ["세움터 특정건축물사용승인신청", "체납 있으면 조건·1년 기한 안내", "일정.사용승인신청일·조건부승인일 기록"],
    9: ["고지서 금액·납부기한 기록", "납부 안내 문자", "납부 영수증 받기"],
    10: ["사용승인서 수령", "건축물대장 기재 문구 확인", "조건부였다면 조건이행 기재 확인"],
    11: ["남는 타법 위반 서면 안내", "완료보고서·인계 목록 전달", "일정.종료일 기록"],
}


def 날(s):
    if not s:
        return None
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def 수(v):
    if v in (None, ""):
        return None
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def 단계번호(s):
    s = str(s or "").strip()
    n = ""
    for ch in s:
        if ch.isdigit():
            n += ch
        else:
            break
    return int(n) if n else 1


def 년월(s):
    s = str(s or "").strip().replace(".", "-").replace("/", "-")
    p = [x for x in s.split("-") if x]
    if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
        y, m = int(p[0]), int(p[1])
        if 1 <= m <= 12:
            return date(y, m, 1)
    if len(p) == 1 and len(p[0]) == 4 and p[0].isdigit():
        return date(int(p[0]), 1, 1)
    return None


def 일년뒤(d):
    try:
        return d.replace(year=d.year + 1)
    except ValueError:  # 2월 29일
        return d.replace(year=d.year + 1, day=28)


# ------------------------------------------------------------------ 기한
def 기한들(프로젝트, 오늘):
    일 = 프로젝트.get("일정") or {}
    승 = 프로젝트.get("사용승인") or {}
    과 = 프로젝트.get("과태료") or {}
    n = 단계번호(프로젝트.get("단계"))
    목록 = []

    def 추가(이름, 기한, 근거, 끝남=False):
        if 기한 is None:
            return
        남은 = (기한 - 오늘).days
        상태 = "완료" if 끝남 else ("지남" if 남은 < 0 else ("임박" if 남은 <= 14 else "여유"))
        목록.append({"기한": 이름, "날짜": 기한.isoformat(), "남은날": 남은, "상태": 상태, "근거": 근거})

    신고일 = 날(일.get("신고일"))
    추가("신고 접수 마감", 신고기간_만료, "부칙 제2·3조(이날까지 접수하면 그 뒤에도 처리)", 끝남=bool(신고일))
    if 신고일:
        추가("건축위원회 심의(신고일+30일)", 신고일 + timedelta(days=30), "법 제6조", 끝남=bool(날(일.get("심의일"))) or n >= 8)
    신청일 = 날(일.get("사용승인신청일"))
    if 신청일:
        추가("사용승인서 교부(신청일+30일)", 신청일 + timedelta(days=30), "법 제6조", 끝남=bool(날(일.get("사용승인일"))) or bool(날(일.get("조건부승인일"))))
    조건부 = 날(일.get("조건부승인일"))
    if 조건부:
        기한 = 날(승.get("조건기한")) or 일년뒤(조건부)
        추가("조건부 사용승인 완납 기한(1년)", 기한, "법 제6조①4호, 영 제8조", 끝남=bool(날(승.get("조건이행일"))))
    납기 = 날(과.get("납부기한"))
    if 납기:
        추가("과태료 납부기한", 납기, "고지서", 끝남=bool(날(과.get("납부일"))))
    계 = 프로젝트.get("계약") or {}
    끝 = 날(계.get("기간_끝"))
    if 끝 and n < 11:
        추가("용역기간 종료", 끝, "계약서", 끝남=False)
    return 목록


# ------------------------------------------------------------------ 점검
def 점검(프로젝트, n, 오늘=None):
    """단계를 마치기 전 프로젝트기록으로 자동 확인할 수 있는 것. 결과: 통과/미비/사람확인"""
    오늘 = 오늘 or date.today()
    건 = 프로젝트.get("건축물") or {}
    검 = 프로젝트.get("검토") or {}
    일 = 프로젝트.get("일정") or {}
    판 = (프로젝트.get("판정") or {}).get("결과", "")
    줄 = []

    def c(항목, ok, 메모="", 사람=False):
        줄.append({"항목": 항목, "결과": "사람확인" if 사람 else ("통과" if ok else "미비"), "메모": 메모})

    if n in (1, 2):
        c("대지위치", bool(건.get("대지위치")))
        c("지자체", bool(검.get("지자체")), "조례 기준이 지자체마다 다름")
        c("건축물 종류(동별)", all((d.get("종류") for d in 검.get("동", []))) and bool(검.get("동")))
        c("완공시기", bool(검.get("완공시기") or 건.get("완공시기")))
        c("이행강제금 이력", "부과횟수" in (검.get("이행강제금") or {}), "없으면 0으로 적음")
        if n == 2:
            c("상담일", bool(날(일.get("상담일"))))
            c("상담 결과 안내문 발송", bool((프로젝트.get("상담") or {}).get("안내한내용")), 사람=not (프로젝트.get("상담") or {}).get("안내한내용"))
    elif n == 3:
        c("판정 기록", bool(판), "가능여부검토.py --write")
        c("판정이 불가가 아님", 판 not in ("불가",), 판)
    elif n == 4:
        계 = 프로젝트.get("계약") or {}
        c("계약일", bool(날(계.get("계약일"))))
        c("계약금액", 수(계.get("계약금액")) is not None)
        c("판정이 불가가 아님", 판 != "불가", 판)
    elif n in (5, 6):
        위반구분 = 건.get("위반구분") or []
        c("위반구분 1개 확정", len(위반구분) == 1, "세움터 저장 후 수정 불가")
        완 = 년월(검.get("완공시기") or 건.get("완공시기"))
        c("완공시기 2023.12 이전", bool(완 and 완 <= 완공_기준일), str(검.get("완공시기") or 건.get("완공시기") or ""))
        c("완공 입증자료 1개 이상", bool(검.get("완공입증자료")))
        대 = 검.get("대지") or {}
        c("대지면적", 수(건.get("대지면적")) is not None)
        c("도로폭·접도길이(실측)", 수(대.get("도로폭")) is not None and 수(대.get("접도길이")) is not None)
        층 = [f for d in 검.get("동", []) for f in d.get("층별", [])]
        c("층별 면적 입력", bool(층) and all(수(f.get("적법면적")) is not None or 수(f.get("위반면적")) is not None for f in 층))
        위반층 = [f for f in 층 if (수(f.get("위반면적")) or 0) > 0]
        c("위반층마다 위반시점", all(f.get("위반시점") for f in 위반층), "별지1 ⑥")
        c("위반층마다 위반유형", all(f.get("위반유형") for f in 위반층), "별지1 ⑤")
        c("판정이 불가가 아님", 판 != "불가", 판 or "가능여부검토.py 다시 실행")
        if n == 5:
            조 = 프로젝트.get("현장조사") or {}
            c("현장조사서 종합의견", bool(조.get("종합의견")))
            c("현장조사서 지장 유무 5개", all((조.get("지장") or {}).get(k) for k in ("구조안전", "소방", "위생", "피난", "도시계획")))
        if n == 6:
            첨 = (프로젝트.get("접수") or {}).get("첨부") or {}
            for k, 이름 in (("설계도서", "설계도서 4종"), ("현장조사서", "현장조사서(건축사 서명)"),
                          ("대지권리서류", "대지 소유·사용권 서류"), ("완공입증자료", "완공 입증자료 묶음")):
                c(f"첨부: {이름}", bool(첨.get(k)))
            if 대.get("소유구분") and 대.get("소유구분") != "자가":
                c("첨부: 사용승낙서·결의서", bool(첨.get("사용승낙_결의서")), 대.get("소유구분"))
            c("신고기간 안", 오늘 <= 신고기간_만료)
            c("건축주 공동인증서 또는 위임", False, 사람=True)
    elif n == 7:
        c("신고일", bool(날(일.get("신고일"))))
        c("접수번호", bool((프로젝트.get("접수") or {}).get("접수번호")))
        보 = (프로젝트.get("심의") or {}).get("보완요구") or []
        한도 = (프로젝트.get("계약") or {}).get("보완대응횟수")
        if 한도 is not None:
            c("보완 횟수가 계약 범위 안", len(보) <= int(한도), f"{len(보)}회 / 계약 {한도}회")
        c("심의 결과", bool((프로젝트.get("심의") or {}).get("결과")))
    elif n == 8:
        c("사용승인 신청일", bool(날(일.get("사용승인신청일"))))
        if 날(일.get("조건부승인일")):
            c("조건·기한 기록", bool((프로젝트.get("사용승인") or {}).get("조건")))
    elif n == 9:
        과 = 프로젝트.get("과태료") or {}
        c("부과액", 수(과.get("부과액")) is not None)
        c("납부기한", bool(날(과.get("납부기한"))))
        c("납부일", bool(날(과.get("납부일"))))
    elif n == 10:
        c("사용승인일", bool(날(일.get("사용승인일"))))
        c("건축물대장 기재 확인", bool(날((프로젝트.get("사용승인") or {}).get("대장확인일"))))
        if 날(일.get("조건부승인일")):
            c("조건이행일", bool(날((프로젝트.get("사용승인") or {}).get("조건이행일"))))
    elif n == 11:
        종 = 프로젝트.get("종료") or {}
        c("타법 위반 안내", bool(종.get("타법위반안내")))
        c("인계일", bool(날(종.get("인계일"))))
        c("종료일", bool(날(일.get("종료일"))))
    return 줄


# ------------------------------------------------------------------ 사진 목록
def 사진목록(프로젝트):
    목록 = []
    for d in (프로젝트.get("검토") or {}).get("동", []):
        for f in d.get("층별", []):
            면적 = 수(f.get("위반면적")) or 0
            if 면적 > 0:
                목록.append({"동": d.get("동명칭") or "", "층": str(f.get("층") or ""), "위반면적": 면적,
                           "위반내용": f.get("위반유형") or "", "위반시점": f.get("위반시점") or "",
                           "찍을 것": "외관(위반부 전체가 보이게), 내부, 구조부(접합부·지지부)"})
    목록.append({"동": "대지", "층": "", "위반면적": 0, "위반내용": "도로·접도",
               "찍을 것": "전면도로 폭(줄자 함께), 접도 부분, 상·하수도·정화조"})
    return 목록


# ------------------------------------------------------------------ 다음 단계
def 다음단계(프로젝트, n):
    if n == 7:
        과 = 프로젝트.get("과태료") or {}
        검 = 프로젝트.get("검토") or {}
        체납 = 수((검.get("이행강제금") or {}).get("체납액")) or 0
        예상 = 수(검.get("예상과태료"))
        if 체납 == 0 and (예상 == 0 or 날(과.get("납부일")) or 수(과.get("부과액")) == 0):
            return 10, "과태료가 없거나 완납이면 8·9단계를 건너뜀"
        return 8, ""
    if n >= 11:
        return None, "마지막 단계"
    return n + 1, ""


def 현황(프로젝트, 오늘):
    n = 단계번호(프로젝트.get("단계"))
    다음, 메모 = 다음단계(프로젝트, n)
    기 = 기한들(프로젝트, 오늘)
    경고 = [f"{x['기한']} {x['날짜']} " + ("지남" if x["상태"] == "지남" else f"D-{x['남은날']}")
          for x in 기 if x["상태"] in ("지남", "임박")]
    if n <= 6 and not 날((프로젝트.get("일정") or {}).get("신고일")) and 오늘 > 신고기간_만료:
        경고.append("신고기간(2028.6.16)이 지나 이 법으로 신고할 수 없음")
    미비 = [x for x in 점검(프로젝트, n, 오늘) if x["결과"] != "통과"]
    return {
        "프로젝트번호": 프로젝트.get("프로젝트번호") or "",
        "기준일": 오늘.isoformat(),
        "단계": f"{n} {단계명[n]}",
        "참고": 참고[n],
        "할일": 할일[n],
        "이 단계 미비": 미비,
        "다음 단계": (f"{다음} {단계명[다음]}" if 다음 else None),
        "다음 단계 메모": 메모,
        "기한": 기,
        "경고": 경고,
    }


def 현황표(프로젝트, r):
    건 = 프로젝트.get("건축물") or {}
    줄 = [f"# 프로젝트 현황: {r['프로젝트번호']}", "",
          f"- 대지위치: {건.get('대지위치') or ''}",
          f"- 기준일: {r['기준일']}",
          f"- 현재 단계: **{r['단계']}** → 다음: {r['다음 단계'] or '없음'} {r['다음 단계 메모']}", ""]
    if r["경고"]:
        줄 += ["## 경고", ""] + [f"- {w}" for w in r["경고"]] + [""]
    줄 += ["## 할 일", ""] + [f"- [ ] {t}" for t in r["할일"]] + [""]
    if r["이 단계 미비"]:
        줄 += ["## 이 단계에서 아직 안 된 것", ""] + [f"- {x['항목']}{' (' + x['메모'] + ')' if x['메모'] else ''}" for x in r["이 단계 미비"]] + [""]
    줄 += ["## 기한", "", "| 기한 | 날짜 | 상태 | 근거 |", "|---|---|---|---|"]
    for x in r["기한"]:
        상태 = x["상태"] if x["상태"] in ("완료", "지남") else f"D-{x['남은날']}"
        줄.append(f"| {x['기한']} | {x['날짜']} | {상태} | {x['근거']} |")
    줄 += ["", f"단계 진행 방법: `{r['참고']}`", ""]
    return "\n".join(줄)


def main(argv=None):
    p = argparse.ArgumentParser(description="특정건축물 프로젝트 현황·기한·점검")
    p.add_argument("프로젝트기록")
    p.add_argument("--today", help="기준일 YYYY-MM-DD (기본: 오늘)")
    p.add_argument("--md", help="현황표(마크다운) 저장 경로")
    p.add_argument("--점검", type=int, metavar="단계", help="그 단계를 마치기 전 자동 점검")
    p.add_argument("--사진목록", action="store_true", help="5단계 현장사진 촬영 목록")
    p.add_argument("--단계", type=int, metavar="번호", help="프로젝트기록의 단계를 이 번호로 (--write와 함께)")
    p.add_argument("--write", action="store_true", help="--단계 값을 프로젝트기록에 기록")
    a = p.parse_args(argv)

    with open(a.프로젝트기록, encoding="utf-8") as f:
        프로젝트 = json.load(f)
        if "사건번호" in 프로젝트:  # v0.1.0 기록
            프로젝트.setdefault("프로젝트번호", 프로젝트.pop("사건번호"))
    오늘 = date.fromisoformat(a.today) if a.today else date.today()

    if a.단계 is not None:
        if a.단계 not in 단계명:
            p.error("단계는 1~11")
        프로젝트["단계"] = f"{a.단계} {단계명[a.단계]}"
        if a.write:
            with open(a.프로젝트기록, "w", encoding="utf-8") as f:
                json.dump(프로젝트, f, ensure_ascii=False, indent=2)
                f.write("\n")

    if a.점검:
        if a.점검 not in 단계명:
            p.error("단계는 1~11")
        줄 = 점검(프로젝트, a.점검, 오늘)
        out = {"단계": f"{a.점검} {단계명[a.점검]}", "점검": 줄,
               "통과": all(x["결과"] == "통과" for x in 줄)}
    elif a.사진목록:
        out = {"사진목록": 사진목록(프로젝트)}
    else:
        out = 현황(프로젝트, 오늘)
        if a.md:
            os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
            with open(a.md, "w", encoding="utf-8") as f:
                f.write(현황표(프로젝트, out))
            out["현황표"] = a.md

    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
