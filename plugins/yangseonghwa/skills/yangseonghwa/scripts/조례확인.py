#!/usr/bin/env python3
"""지역별 조례 확인: 특정건축물정리법이 지자체 조례에 맡긴 기준을 지자체 이름으로 찾아 알려 준다

사용법:
  python3 조례확인.py 영등포구                 # 이름 일부만 써도 됨(영등포, 서울 영등포구 등)
  python3 조례확인.py --목록                   # 스킬에 들어 있는 지자체 전체
  python3 조례확인.py 괴산군 --today 2027-03-02
  # 대화 중 웹 검색·구청 문의로 새로 확인한 값을 프로젝트기록에 남김(가능여부검토.py가 먼저 씀)
  python3 조례확인.py --기록 프로젝트기록.json --상한 330 --주차장 "설치기준 1/2" \\
      --근거 "○○군 특정건축물 정리 조례 제3조" --출처 "<링크 또는 '○○구청 건축과 전화'>" --write

알려 주는 것:
  - 단독주택 연면적 상한(부칙 제4조: 조례가 없으면 165㎡, 조례로 330㎡까지)
  - 부설주차장 완화(법 제7조③)
  - 스킬 목록의 조사 기준일과 그로부터 지난 날수, 다시 확인할 곳과 웹 검색어
  - 늘 "접수 전 구청 확인" 안내

조례는 새로 제정·개정될 수 있다. 이 목록은 references/지자체조례.json의 조사 시점 기준이다.
"""
import argparse
import json
import os
import re
import sys
from datetime import date

스킬폴더 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
목록파일 = os.path.join(스킬폴더, "references", "지자체조례.json")
시도약칭 = {
    "서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시", "인천": "인천광역시", "광주": "광주광역시",
    "대전": "대전광역시", "울산": "울산광역시", "세종": "세종특별자치시", "경기": "경기도", "강원": "강원특별자치도",
    "충북": "충청북도", "충남": "충청남도", "전북": "전북특별자치도", "전남": "전라남도", "경북": "경상북도",
    "경남": "경상남도", "제주": "제주특별자치도",
}
구청확인 = "조례는 새로 생기거나 바뀔 수 있습니다. 접수 전에 해당 구청(시·군청) 건축과에 조례 제정·개정 여부를 꼭 확인하세요."


def 목록읽기():
    with open(목록파일, encoding="utf-8") as f:
        return json.load(f)


def _정리(s):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    for 약, 전체 in 시도약칭.items():
        if s.startswith(약 + " ") or s == 약:
            s = 전체 + s[len(약):]
    return s


def 찾기(db, 이름):
    """지자체 이름(일부)으로 목록의 키를 찾는다. 없으면 None. 여러 개면 가장 짧은 일치."""
    s = _정리(이름)
    if not s:
        return None
    키들 = [k for k in db if not k.startswith("_")]
    if s in 키들:
        return s
    끝 = s.split(" ")[-1]
    후보 = [k for k in 키들 if k.endswith(s) or k.split(" ")[-1] == 끝 or k.split(" ")[-1].rstrip("시군구") == 끝.rstrip("시군구")]
    if s.count(" ") and 후보:
        후보 = [k for k in 후보 if k.startswith(s.split(" ")[0])] or 후보
    return min(후보, key=len) if 후보 else None


def 확인(이름, 오늘=None, db=None):
    db = db or 목록읽기()
    오늘 = 오늘 or date.today()
    기준일 = db.get("_기준일", "")
    지난날 = (오늘 - date.fromisoformat(기준일)).days if 기준일 else None
    키 = 찾기(db, 이름)
    시도 = None
    if not 키:
        s = _정리(이름)
        시도 = next((v for v in 시도약칭.values() if s.startswith(v)), None)
    정보 = db.get(키) if 키 else db["_기본값"]
    상한 = 정보.get("단독주택_상한")
    if not 키:
        상태, 요약 = "목록에 없음", (f"{이름}은(는) 스킬의 조례 목록에 없습니다. 조례가 확인되기 전까지 단독주택은 165㎡ 이하만 대상으로 보고(부칙 제4조), "
                                   "주차장 완화도 없는 것으로 봅니다.")
    elif 상한 is None:
        상태, 요약 = "조례 있음·내용 미확인", f"{키}에는 이 법의 위임 조례가 있지만 단독주택 상한과 주차장 완화 내용은 아직 원문으로 확인하지 못했습니다."
    else:
        상태 = "확인됨"
        요약 = (f"{키}: 단독주택 연면적 상한 {상한}㎡"
                + (" (165㎡ 초과~330㎡ 조례 없음)" if 상한 == 165 else " (조례로 확대)")
                + f", 부설주차장 완화 {정보.get('주차장_완화')}.")
    지역 = 키 or 이름
    결과 = {
        "지자체": 지역, "상태": 상태, "요약": 요약,
        "단독주택_상한": 상한 if 키 else 165, "단독주택_근거": 정보.get("단독주택_근거"),
        "주차장_완화": 정보.get("주차장_완화"), "주차장_근거": 정보.get("주차장_근거"),
        "주차장_일반기준": 정보.get("주차장_일반기준"), "지원센터": 정보.get("지원센터"),
        "출처": 정보.get("출처", ""), "다시확인": 정보.get("다시확인", ""),
        "목록기준일": 기준일, "기준일부터": f"{지난날}일" if 지난날 is not None else "",
        "근거조문": "부칙 제4조(단독주택 165~330㎡ 구간), 법 제7조③(부설주차장 완화), 법 제3조①2호",
        "다시확인할곳": [
            "국가법령정보센터(law.go.kr) 자치법규 검색: '특정건축물' 또는 '" + str(지역).split(" ")[-1] + " 특정건축물'",
            "자치법규정보시스템(elis.go.kr) 해당 지자체 입법예고·조례안",
            "해당 구청(시·군청) 건축과 전화 문의",
        ],
        "웹검색어": [f"{지역} 특정건축물 정리 조례", f"{str(지역).split(' ')[-1]} 특정건축물 조례 단독주택 330", f"{str(지역).split(' ')[-1]} 특정건축물 부설주차장 완화 조례"],
        "구청확인": 구청확인,
    }
    if 시도:
        결과["시도"] = 시도
    if 지난날 is not None and 지난날 > 30:
        결과["경고"] = f"조례 목록이 {지난날}일 전 조사입니다. 웹 검색이 되면 위 검색어로 새 조례가 생겼는지 먼저 확인하세요."
    return 결과


def 목록(db=None):
    db = db or 목록읽기()
    줄 = []
    for k, v in db.items():
        if k.startswith("_"):
            continue
        상한 = v.get("단독주택_상한")
        줄.append({"지자체": k, "단독주택_상한": 상한 if 상한 is not None else "미확인", "주차장_완화": v.get("주차장_완화"), "확인일": v.get("확인일")})
    return {"목록기준일": db.get("_기준일"), "확인방법": db.get("_확인방법"), "지자체": 줄, "구청확인": 구청확인}


def 기록하기(경로, a):
    with open(경로, encoding="utf-8") as f:
        기록 = json.load(f)
    값 = {"단독주택_상한": a.상한, "주차장_완화": a.주차장, "단독주택_근거": a.근거, "출처": a.출처,
         "확인일": a.today or date.today().isoformat()}
    값 = {k: v for k, v in 값.items() if v not in (None, "")}
    기록.setdefault("검토", {})["조례확인"] = 값
    if a.write:
        with open(경로, "w", encoding="utf-8") as f:
            json.dump(기록, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return {"프로젝트기록": 경로, "검토.조례확인": 값, "저장": bool(a.write)}


def main(argv=None):
    p = argparse.ArgumentParser(description="지역별 특정건축물 조례 확인")
    p.add_argument("지자체", nargs="?")
    p.add_argument("--목록", action="store_true")
    p.add_argument("--today")
    p.add_argument("--기록", help="새로 확인한 값을 남길 프로젝트기록.json")
    p.add_argument("--상한", type=float, help="단독주택 연면적 상한(165 또는 330 이하)")
    p.add_argument("--주차장", help="주차장 완화 내용(없음, 면제, 설치기준 1/2 등)")
    p.add_argument("--근거")
    p.add_argument("--출처")
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    오늘 = date.fromisoformat(a.today) if a.today else None
    if a.기록:
        if a.상한 is not None and not (165 <= a.상한 <= 330):
            p.error("--상한은 165~330 사이여야 합니다(부칙 제4조)")
        결과 = 기록하기(a.기록, a)
    elif a.목록:
        결과 = 목록()
    elif a.지자체:
        결과 = 확인(a.지자체, 오늘)
    else:
        p.error("지자체 이름이나 --목록이 필요합니다")
    json.dump(결과, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
