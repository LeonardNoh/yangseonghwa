#!/usr/bin/env bash
# 예시 프로젝트로 스크립트를 모두 실행해 오류 없이 끝나는지 확인한다.
# 사용법: bash tests/smoke.sh   (계약서 작성은 python-docx가 있을 때만)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
S="$ROOT/plugins/yangseonghwa/skills/yangseonghwa"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT

ok() { echo "ok  $*"; }

# JSON 양식이 모두 읽히는지
for f in "$S"/templates/*.json "$ROOT"/tests/fixtures/*.json "$S"/references/*.json \
         "$ROOT"/.claude-plugin/marketplace.json "$ROOT"/.agents/plugins/marketplace.json \
         "$ROOT"/plugins/yangseonghwa/plugin.json "$ROOT"/plugins/yangseonghwa/.claude-plugin/plugin.json; do
  python3 -c 'import json,sys; json.load(open(sys.argv[1],encoding="utf-8"))' "$f"
done
ok "JSON 파일"

# 두 plugin.json 버전이 같은지
python3 - "$ROOT" <<'PY'
import json,sys
r=sys.argv[1]
a=json.load(open(f"{r}/plugins/yangseonghwa/plugin.json",encoding="utf-8"))["version"]
b=json.load(open(f"{r}/plugins/yangseonghwa/.claude-plugin/plugin.json",encoding="utf-8"))["version"]
assert a==b, f"버전 불일치 {a} != {b}"
PY
ok "plugin.json 버전 일치"

# 빈 양식: 1단계 현황
cp "$S/templates/프로젝트기록_양식.json" "$T/빈.json"
python3 "$S/scripts/프로젝트현황.py" "$T/빈.json" --today 2026-12-21 --md "$T/빈.md" > "$T/빈_현황.json"
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r["단계"].startswith("1 "), r["단계"]' "$T/빈_현황.json"
ok "빈 양식 현황"

# 3단계 검토 예시: 가능, 과태료 280만원
cp "$ROOT/tests/fixtures/검토예시.json" "$T/검토.json"
python3 "$S/scripts/가능여부검토.py" "$T/검토.json" --today 2026-12-21 --md "$T/검토.md" --write > "$T/검토_결과.json"
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r["종합"]=="가능", r["종합"]; assert r["과태료"]["과태료"]==2800000' "$T/검토_결과.json"
python3 "$S/scripts/프로젝트현황.py" "$T/검토.json" --today 2026-12-21 > /dev/null
ok "가능여부검토 예시"

# 진행 예시: 9단계, 과태료 납부기한 임박 경고, 5·7·8단계 점검 통과
P="$ROOT/tests/fixtures/진행예시.json"
python3 "$S/scripts/프로젝트현황.py" "$P" --today 2027-04-20 > "$T/진행.json"
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r["단계"].startswith("9 "); assert any("과태료 납부기한" in w for w in r["경고"]), r["경고"]' "$T/진행.json"
for n in 5 7 8; do
  python3 "$S/scripts/프로젝트현황.py" "$P" --점검 $n --today 2027-04-20 \
    | python3 -c 'import json,sys; r=json.load(sys.stdin); assert r["통과"], r'
done
python3 "$S/scripts/프로젝트현황.py" "$P" --사진목록 > /dev/null
cp "$P" "$T/진행_복사.json"
python3 "$S/scripts/프로젝트현황.py" "$T/진행_복사.json" --단계 10 --write > /dev/null
python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["단계"]=="10 사용승인"' "$T/진행_복사.json"
ok "프로젝트현황 진행 예시"

# 지역별 조례 확인
python3 "$S/scripts/조례확인.py" 영등포 --today 2026-12-21 | python3 -c 'import json,sys; r=json.load(sys.stdin); assert r["지자체"]=="서울특별시 영등포구" and r["단독주택_상한"]==165 and "구청" in r["구청확인"], r'
python3 "$S/scripts/조례확인.py" 금산군 | python3 -c 'import json,sys; r=json.load(sys.stdin); assert r["상태"]=="조례 있음·내용 미확인", r'
python3 "$S/scripts/조례확인.py" "부산 해운대구" | python3 -c 'import json,sys; r=json.load(sys.stdin); assert r["상태"]=="목록에 없음" and r["단독주택_상한"]==165, r'
python3 "$S/scripts/조례확인.py" --목록 > /dev/null
# 단독 300㎡: 괴산군(330) 통과, 금산군(미확인) 확인 필요, 영등포구(165) 불가 → 조례확인 기록으로 330이면 통과
python3 - "$ROOT/tests/fixtures/검토예시.json" "$T" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
d["검토"]["동"] = [{"동명칭": "주건축물", "종류": "단독", "층별": [{"층": "1", "용도": "단독", "주거": True, "적법면적": 200, "위반면적": 100}]}]
for 이름, 지자체 in (("괴산", "충청북도 괴산군"), ("금산", "충청남도 금산군"), ("영등포", "서울특별시 영등포구")):
    d["검토"]["지자체"] = 지자체
    json.dump(d, open(f"{sys.argv[2]}/단독_{이름}.json", "w", encoding="utf-8"), ensure_ascii=False)
PY
규모() { python3 "$S/scripts/가능여부검토.py" "$1" --today 2026-12-21 | python3 -c 'import json,sys; r=json.load(sys.stdin); print([h["결과"] for h in r["항목"] if h["항목"].startswith("규모")][0])'; }
test "$(규모 "$T/단독_괴산.json")" = "통과"
test "$(규모 "$T/단독_금산.json")" = "확인필요"
test "$(규모 "$T/단독_영등포.json")" = "불가"
python3 "$S/scripts/조례확인.py" --기록 "$T/단독_영등포.json" --상한 330 --근거 "시험" --출처 "시험" --write > /dev/null
test "$(규모 "$T/단독_영등포.json")" = "통과"
ok "지역별 조례 확인"

# 4단계 계약서
if python3 -c 'import docx' 2>/dev/null; then
  python3 "$S/scripts/계약서작성.py" "$P" "$S/templates/사무소정보_양식.json" "$T/계약서.docx" > /dev/null
  test -s "$T/계약서.docx"
  ok "계약서 작성"
else
  echo "skip 계약서 작성 (python-docx 없음)"
fi
# 상담카드
test -s "$S/templates/상담카드.pdf"
if python3 -c 'import reportlab' 2>/dev/null; then
  python3 "$S/scripts/상담카드.py" "$T/카드.pdf" --프로젝트기록 "$P" > "$T/카드.json"
  test -s "$T/카드.pdf"
  ok "상담카드 작성 ($(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["글꼴"])' "$T/카드.json"))"
else
  echo "skip 상담카드 작성 (reportlab 없음)"
fi
# 프로젝트 폴더
test -s "$S/templates/서식/별지1_특정건축물신고서.pdf"
test -s "$S/templates/계약서_빈양식.docx"
test -s "$S/templates/서식/별지2_특정건축물현장조사서.pdf"
python3 "$S/scripts/프로젝트폴더.py" "$T/작업" --프로젝트번호 시험-001 --주소 "시험시 시험동 1" > /dev/null
C="$T/작업/프로젝트_시험-001"
for f in 프로젝트기록.json README.md 01_상담/상담카드.pdf 03_계약/계약서_빈양식.docx 04_현장조사/별지2_특정건축물현장조사서.pdf 04_현장조사/현장조사_의견작성표.md \
         05_설계도서/설계도서_목록.md 06_신고/별지1_특정건축물신고서.pdf 06_신고/신고서_입력값.md 06_신고/첨부서류_체크리스트.md; do
  test -s "$C/$f" || { echo "없음: $f"; exit 1; }
done
python3 "$S/scripts/프로젝트폴더.py" "$T/작업" --프로젝트번호 시험-002 --프로젝트기록 "$P" > /dev/null
echo "손메모" >> "$T/작업/프로젝트_시험-002/01_상담/상담메모.md"
python3 "$S/scripts/프로젝트폴더.py" "$T/작업/프로젝트_시험-002" --갱신 > /dev/null
grep -q 손메모 "$T/작업/프로젝트_시험-002/01_상담/상담메모.md"
grep -q "옥탑" "$T/작업/프로젝트_시험-002/04_현장조사/현장조사_의견작성표.md"
ok "프로젝트 폴더 개설·갱신"

# 웹·앱: 프로젝트 zip 만들기 → 다른 작업 공간에서 풀어 갱신 → 새 zip
python3 "$S/scripts/프로젝트폴더.py" "$T/웹" --프로젝트번호 웹-001 --주소 "시험시 시험동 2" \
  --사무소정보 "$S/templates/사무소정보_양식.json" --zip > "$T/웹.json"
Z="$T/웹/프로젝트_웹-001.zip"
test -s "$Z"
python3 - "$Z" <<'PY'
import sys, zipfile
n = zipfile.ZipFile(sys.argv[1]).namelist()
assert all(x.startswith("프로젝트_웹-001/") for x in n), n[:3]
for f in ("프로젝트기록.json", "사무소정보.json", "01_상담/상담카드.pdf", "04_현장조사/사진/"):
    assert f"프로젝트_웹-001/{f}" in n, f
PY
mkdir "$T/다음대화" && cp "$Z" "$T/다음대화/"
python3 "$S/scripts/프로젝트폴더.py" "$T/다음대화/프로젝트_웹-001.zip" --갱신 --zip > "$T/웹2.json"
python3 -c 'import json,sys,os; r=json.load(open(sys.argv[1])); assert os.path.exists(r["zip"]) and r["프로젝트폴더"].endswith("프로젝트_웹-001"), r' "$T/웹2.json"
python3 "$S/scripts/프로젝트묶음.py" 풀기 "$T/다음대화/프로젝트_웹-001.zip" "$T/풀기" > /dev/null
test -s "$T/풀기/프로젝트_웹-001/프로젝트기록.json"
ok "프로젝트 zip 주고받기"

# v0.1.0에서 받은 사건 zip(사건기록.json, 키 사건번호)도 이어서 쓴다
mkdir -p "$T/옛/사건_옛-001"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); d["사건번호"]=d.pop("프로젝트번호"); json.dump(d,open(sys.argv[2],"w"),ensure_ascii=False)' "$P" "$T/옛/사건_옛-001/사건기록.json"
(cd "$T/옛" && python3 -c 'import shutil; shutil.make_archive("사건_옛-001","zip",".","사건_옛-001")')
python3 "$S/scripts/프로젝트폴더.py" "$T/옛/사건_옛-001.zip" --갱신 --zip "$T/옛/새.zip" > /dev/null
python3 - "$T/옛/새.zip" <<'PY'
import sys, zipfile, json
z = zipfile.ZipFile(sys.argv[1]); n = z.namelist()
기록 = [x for x in n if x.endswith("/프로젝트기록.json")]
assert 기록 and not any(x.endswith("사건기록.json") for x in n), n[:5]
assert json.loads(z.read(기록[0]))["프로젝트번호"] == "예시-001"
PY
ok "v0.1.0 사건 zip 이어 쓰기"

# 내장 한글 글꼴
test -s "$S/templates/글꼴/NanumGothic-Regular.ttf"
if python3 -c 'import reportlab' 2>/dev/null; then
  python3 "$S/scripts/상담카드.py" "$T/카드2.pdf" | grep -q NanumGothic-Regular.ttf
  ok "상담카드 내장 글꼴"
fi

# 웹·앱 업로드용 zip
python3 "$ROOT/tools/build_web_zip.py" "$T/dist" > "$T/dist.json"
python3 - "$T/dist.json" <<'PY'
import json, sys, zipfile
r = json.load(open(sys.argv[1]))
n = zipfile.ZipFile(r["zip"]).namelist()
assert "yangseonghwa/SKILL.md" in n and all(x.startswith("yangseonghwa/") for x in n), n[:3]
assert not any("__pycache__" in x for x in n)
import os
d = os.path.dirname(r["zip"])
for f in ("yangseonghwa.zip", "yangseonghwa-chatgpt-instructions.txt"):
    assert os.path.exists(os.path.join(d, f)), f
PY
ok "웹·앱 업로드 zip"
echo "모두 통과"
