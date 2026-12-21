#!/usr/bin/env python3
"""특정건축물 상담카드(PDF, A4 2쪽): 상담 때 출력해 손으로 채우는 질문지

사용법:
  python3 상담카드.py 출력/상담카드.pdf                          # 빈 카드
  python3 상담카드.py 출력/상담카드_<프로젝트번호>.pdf --프로젝트기록 프로젝트기록.json  # 아는 값을 미리 채움
  python3 상담카드.py 출력/상담카드.pdf --사무소정보 사무소정보.json        # 머리에 사무소명·연락처
  옵션: --font <글꼴 .ttf/.ttc 경로> [--font-bold <굵은 글꼴 경로>]

- reportlab이 필요하다: pip install reportlab
- 한글 글꼴은 스킬에 넣은 나눔고딕(templates/글꼴/)을 먼저 쓰고, 없으면 맑은 고딕(Windows), Apple SD 고딕 Neo(macOS), 나눔고딕·Pretendard(.ttf)를 차례로 찾아 PDF에 넣는다.
  없으면 PDF 보기 프로그램의 한글 글꼴을 쓰는 방식(HYGothic)으로 만든다.
- 질문 순서는 프로젝트기록의 `검토` 항목과 references/연락상담단계.md의 첫 질문 목록을 따른다.
  카드를 채운 뒤에는 그 값을 프로젝트기록에 옮겨 적고 가능여부검토.py를 돌린다.

근거: 「특정건축물 정리에 관한 특별조치법」(법률 제21820호) 제2·3·6·7·9조, 부칙 제2~4조, 업무처리 가이드(2026.12.16).
"""
import argparse
import glob
import json
import os
import sys

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
except ImportError:
    sys.exit("reportlab이 없습니다. 먼저 설치하세요: pip install reportlab")

W, H = A4
좌, 우 = 14 * mm, W - 14 * mm
폭 = 우 - 좌
잉크 = colors.HexColor("#1a1a1a")
보조 = colors.HexColor("#555555")
선색 = colors.HexColor("#9a9a9a")
띠색 = colors.HexColor("#e9eef5")
채움색 = colors.HexColor("#0b4fa8")

# ------------------------------------------------------------------ 글꼴
# 스킬에 넣은 나눔고딕(SIL OFL 1.1)을 먼저 쓴다. 웹·앱의 작업 공간에는 한글 글꼴이 없는 경우가 많다.
_내장 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "글꼴")
후보 = [
    (os.path.join(_내장, "NanumGothic-Regular.ttf"), os.path.join(_내장, "NanumGothic-Bold.ttf"), 0),
    ("C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf", 0),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", "/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),
    ("/Library/Fonts/NanumGothic.ttf", "/Library/Fonts/NanumGothicBold.ttf", 0),
    (os.path.expanduser("~/Library/Fonts/NanumGothic.ttf"), os.path.expanduser("~/Library/Fonts/NanumGothicBold.ttf"), 0),
]
for p in glob.glob("/usr/share/fonts/**/NanumGothic.ttf", recursive=True):
    후보.append((p, os.path.join(os.path.dirname(p), "NanumGothicBold.ttf"), 0))
for p in glob.glob("/usr/share/fonts/**/Pretendard-Regular.ttf", recursive=True) + \
        glob.glob(os.path.expanduser("~/.fonts/**/Pretendard-Regular.ttf"), recursive=True):
    후보.append((p, p.replace("Regular", "Bold"), 0))


# 글꼴에 없는 글자는 뜻이 같은 글자로 바꿔 쓴다(나눔고딕에는 ㎡·①이 없다).
대체글자 = {"㎡": "m²", "①": " 1항", "②": " 2항", "③": " 3항", "④": " 4항", "⑤": " 5항", "−": "-"}
없는글자 = set()


def 글자(s):
    if not 없는글자 or not s:
        return s
    return "".join(대체글자.get(ch, ch) if ch in 없는글자 else ch for ch in s)


class 글자캔버스(canvas.Canvas):
    def drawString(self, x, y, s, *a, **k):
        return super().drawString(x, y, 글자(s), *a, **k)

    def drawCentredString(self, x, y, s, *a, **k):
        return super().drawCentredString(x, y, 글자(s), *a, **k)

    def drawRightString(self, x, y, s, *a, **k):
        return super().drawRightString(x, y, 글자(s), *a, **k)


def _없는글자_찾기(글꼴):
    표 = getattr(getattr(글꼴, "face", None), "charToGlyph", None)
    없는글자.clear()
    if 표 is not None:
        없는글자.update(ch for ch in 대체글자 if ord(ch) not in 표)


def 글꼴_등록(경로=None, 굵은경로=None):
    """(보통, 굵게, 설명)을 돌려준다."""
    목록 = [(경로, 굵은경로 or 경로, 0)] if 경로 else 후보
    for 보통, 굵게, idx in 목록:
        if not 보통 or not os.path.exists(보통):
            continue
        try:
            pdfmetrics.registerFont(TTFont("KR", 보통, subfontIndex=idx))
            _없는글자_찾기(pdfmetrics.getFont("KR"))
            if 굵게 and os.path.exists(굵게) and 굵게 != 보통:
                pdfmetrics.registerFont(TTFont("KR-B", 굵게, subfontIndex=idx))
                return "KR", "KR-B", 보통
            return "KR", "KR", 보통
        except Exception:
            if 경로:
                sys.exit(f"글꼴을 읽을 수 없습니다: {경로} (TrueType .ttf/.ttc만 됩니다)")
            continue
    pdfmetrics.registerFont(UnicodeCIDFont("HYGothic-Medium"))
    return "HYGothic-Medium", "HYGothic-Medium", "HYGothic-Medium(PDF에 넣지 않음)"


# ------------------------------------------------------------------ 프로젝트기록에서 미리 채울 값
def 값(d, 경로, 기본=""):
    for k in 경로.split("."):
        if not isinstance(d, dict):
            return 기본
        d = d.get(k)
    if d in (None, "", []):
        return 기본
    return d


def 숫자글(v):
    if v in (None, ""):
        return ""
    try:
        f = float(str(v).replace(",", ""))
    except ValueError:
        return str(v)
    return f"{f:,.0f}" if f == int(f) else f"{f:,.2f}"


class 카드:
    def __init__(self, c, 보통, 굵게, 프로젝트, 사무소):
        self.c, self.f, self.b = c, 보통, 굵게
        self.프로젝트, self.사무소 = 프로젝트 or {}, 사무소 or {}
        self.y = H - 14 * mm
        self.쪽 = 1

    # 기본 그리기 ---------------------------------------------------
    def 글(self, x, y, s, 크기=9, 굵게=False, 색=잉크):
        self.c.setFont(self.b if 굵게 else self.f, 크기)
        self.c.setFillColor(색)
        self.c.drawString(x, y, s)
        return x + pdfmetrics.stringWidth(글자(s), self.b if 굵게 else self.f, 크기)

    def 손글(self, x, y, s, 크기=9):
        if s:
            self.글(x + 1.2, y + 0.6, str(s), 크기, 색=채움색)

    def 밑줄(self, x, y, 길이, 채움=""):
        self.c.setStrokeColor(선색)
        self.c.setLineWidth(0.5)
        self.c.line(x, y - 1.6, x + 길이, y - 1.6)
        self.손글(x, y, 채움)
        return x + 길이

    def 상자(self, x, y, 체크=False, 크기=7.2):
        self.c.setStrokeColor(잉크)
        self.c.setLineWidth(0.6)
        self.c.rect(x, y - 0.8, 크기, 크기, stroke=1, fill=0)
        if 체크:
            self.c.setStrokeColor(채움색)
            self.c.setLineWidth(1.3)
            self.c.line(x + 1.3, y + 2.6, x + 3.0, y + 0.9)
            self.c.line(x + 3.0, y + 0.9, x + 6.2, y + 5.6)
        return x + 크기 + 2.2

    def 선택(self, x, y, 항목, 선택됨=(), 간격=7):
        for s in 항목:
            x = self.상자(x, y, s in 선택됨)
            x = self.글(x, y, s) + 간격
        return x

    def 줄바꿈(self, 높이=17.5):
        self.y -= 높이

    def 섹션(self, 번호, 제목, 설명=""):
        self.y -= 8
        self.c.setFillColor(띠색)
        self.c.rect(좌, self.y - 3.2, 폭, 13.5, stroke=0, fill=1)
        x = self.글(좌 + 3, self.y, f"{번호}  {제목}", 10, 굵게=True)
        if 설명:
            self.글(x + 8, self.y, 설명, 7.4, 색=보조)
        self.y -= 19

    def 항목(self, 라벨, x=None, 라벨폭=None):
        x = 좌 + 3 if x is None else x
        끝 = self.글(x, self.y, 라벨, 9, 굵게=True)
        return max(끝 + 4, x + 라벨폭) if 라벨폭 else 끝 + 4

    def 표(self, 머리, 너비, 행들, 행높이=19, 머리높이=14):
        x0, y = 좌, self.y + 9
        self.c.setStrokeColor(선색)
        self.c.setLineWidth(0.5)
        총 = sum(너비)
        배율 = 폭 / 총
        너비 = [w * 배율 for w in 너비]
        self.c.setFillColor(colors.HexColor("#f4f4f4"))
        self.c.rect(x0, y - 머리높이, 폭, 머리높이, stroke=0, fill=1)
        xs = [x0]
        for w in 너비:
            xs.append(xs[-1] + w)
        for i, h in enumerate(머리):
            self.c.setFont(self.b, 7.6)
            self.c.setFillColor(잉크)
            self.c.drawCentredString((xs[i] + xs[i + 1]) / 2, y - 머리높이 + 3.8, h)
        전체높이 = 머리높이 + 행높이 * len(행들)
        for xx in xs:
            self.c.line(xx, y, xx, y - 전체높이)
        self.c.line(x0, y, x0 + 폭, y)
        yy = y - 머리높이
        self.c.line(x0, yy, x0 + 폭, yy)
        for 행 in 행들:
            for i, 칸 in enumerate(행):
                if 칸 == "□":
                    self.상자((xs[i] + xs[i + 1]) / 2 - 3.6, yy - 행높이 + 4.6)
                elif isinstance(칸, tuple):  # ("□", 체크여부)
                    self.상자((xs[i] + xs[i + 1]) / 2 - 3.6, yy - 행높이 + 4.6, 칸[1])
                elif 칸:
                    self.손글(xs[i] + 1.5, yy - 행높이 + 4.2, 칸, 8.4)
            yy -= 행높이
            self.c.line(x0, yy, x0 + 폭, yy)
        self.y = yy - 10

    def 메모칸(self, 제목="상담 메모"):
        아래 = 15 * mm
        if self.y - 아래 < 40:
            return
        self.y -= 4
        self.c.setStrokeColor(선색)
        self.c.setLineWidth(0.6)
        self.c.rect(좌, 아래, 폭, self.y - 아래, stroke=1, fill=0)
        self.글(좌 + 4, self.y - 11, 제목, 8.6, 굵게=True, 색=보조)
        yy = self.y - 30
        self.c.setLineWidth(0.3)
        self.c.setDash(1, 2)
        while yy > 아래 + 8:
            self.c.line(좌 + 4, yy, 우 - 4, yy)
            yy -= 18
        self.c.setDash()

    def 쪽끝(self):
        self.c.setFont(self.f, 6.8)
        self.c.setFillColor(보조)
        self.c.drawString(좌, 9 * mm, "신고기간 2026.12.17 ~ 2028.6.16 (이날까지 접수하면 그 뒤에도 처리, 부칙 제2·3조) · "
                          "업무 보조용 질문지이며 최종 판단은 허가권자·건축위원회를 따릅니다.")
        self.c.drawRightString(우, 9 * mm, f"{self.쪽} / 2")
        self.c.showPage()
        self.쪽 += 1
        self.y = H - 14 * mm

    # 내용 -----------------------------------------------------------
    def 머리(self):
        s, o = self.프로젝트, self.사무소
        self.글(좌, self.y, "특정건축물 상담카드", 16, 굵게=True)
        if o.get("사무소명"):
            self.c.setFont(self.f, 8)
            self.c.setFillColor(보조)
            self.c.drawRightString(우, self.y + 4, f"{o.get('사무소명', '')}  {o.get('건축사', '')}")
            self.c.drawRightString(우, self.y - 6, o.get("전화번호", ""))
        self.y -= 11
        self.글(좌, self.y, "「특정건축물 정리에 관한 특별조치법」 사용승인 가능 여부를 첫 상담에서 확인하기 위한 질문지. "
                "모르는 칸은 비우고 \"?\" 표시.", 7.6, 색=보조)
        self.y -= 15
        x = self.항목("프로젝트번호", 좌)
        x = self.밑줄(x, self.y, 72, 값(s, "프로젝트번호")) + 10
        x = self.항목("상담일", x)
        x = self.밑줄(x, self.y, 70, 값(s, "일정.상담일")) + 10
        x = self.항목("상담자", x)
        x = self.밑줄(x, self.y, 50) + 10
        x = self.항목("경로", x)
        경로 = 값(s, "상담.경로")
        self.선택(x, self.y, ["전화", "방문", "소개"], [경로] if 경로 else [], 5)
        self.y -= 6

    def 쪽1(self):
        s = self.프로젝트
        검 = s.get("검토") or {}
        self.섹션("1", "건축주", "개인정보는 프로젝트기록에만 보관")
        x = self.항목("성명")
        x = self.밑줄(x, self.y, 120, 값(s, "건축주.성명")) + 12
        x = self.항목("연락처", x)
        self.밑줄(x, self.y, 우 - x - 3, 값(s, "건축주.전화번호"))
        self.줄바꿈()
        x = self.항목("상담자와 관계")
        self.선택(x, self.y, ["본인(소유자)", "가족", "임차인", "중개사", "기타 ______"])
        self.줄바꿈()
        x = self.항목("건물 소유")
        self.선택(x, self.y, ["단독 소유", "공동 소유", "집합건물(호별 소유)", "법인"])
        self.줄바꿈(16)

        self.섹션("2", "건물 기본", "규모 기준이 종류마다 다름 (법 제3조①, 부칙 제4조)")
        x = self.항목("주소(지번)")
        self.밑줄(x, self.y, 우 - x - 3, 값(s, "건축물.대지위치"))
        self.줄바꿈()
        x = self.항목("지자체(시·군·구)")
        x = self.밑줄(x, self.y, 120, 값(검, "지자체")) + 8
        x = self.글(x, self.y, "단독 165~330㎡ 조례:", 8.2) + 4
        self.선택(x, self.y, ["있음", "없음(165㎡까지)", "확인 필요"])
        self.줄바꿈()
        종류들 = [d.get("종류") for d in 검.get("동", []) if d.get("종류")]
        x = self.항목("대장상 용도")
        self.선택(x, self.y, ["단독", "다가구", "다세대", "근린생활시설", "대장 없음(무허가)", "기타"],
                [{"근생주택": "근린생활시설"}.get(k, k) for k in 종류들])
        self.줄바꿈()
        x = self.항목("사용승인일")
        x = self.밑줄(x, self.y, 70, 값(검, "사용승인일")) + 4
        x = self.글(x, self.y, "(1990.4.21 이전이면 사실상 다가구 판단 가능)", 7.4, 색=보조) + 10
        x = self.항목("층수", x)
        x = self.글(x, self.y, "지상") + 2
        x = self.밑줄(x, self.y, 18, 값(s, "건축물.지상층수")) + 4
        x = self.글(x, self.y, "지하") + 2
        self.밑줄(x, self.y, 18, 값(s, "건축물.지하층수"))
        self.줄바꿈()
        x = self.항목("대장 연면적")
        x = self.밑줄(x, self.y, 55, 숫자글(값(s, "건축물.연면적"))) + 2
        x = self.글(x, self.y, "㎡") + 12
        x = self.항목("실제 사는 가구(세대) 수", x)
        x = self.밑줄(x, self.y, 30, 값(s, "건축물.세대수")) + 12
        x = self.항목("동 수", x)
        self.밑줄(x, self.y, 25, 값(s, "건축물.동수"))
        self.줄바꿈(16)
        self.글(좌 + 3, self.y, "사실상 다가구 확인: 대장은 단독인데 여러 가구가 따로 살면 층·호별로 적는다 (가이드: 실제 다가구면 660㎡ 적용)",
               7.8, 색=보조)
        self.줄바꿈(13)
        self.표(["층·호", "가구 수", "출입구 따로", "부엌 따로", "욕실 따로", "전입세대", "임대 여부", "메모"],
               [12, 9, 11, 10, 10, 10, 10, 28], [[""] * 1 + ["", "□", "□", "□", "", "□", ""] for _ in range(4)])

        self.섹션("3", "위반 내용", "유형 가·나·다목 (법 제2조), 면적은 위반부분 포함 (법 제3조①)")
        x = self.항목("유형")
        x = self.선택(x, self.y, ["허가·신고 없이 지음(가목)", "허가는 받았으나 사용승인 못 받음(나목)", "무단 용도변경(다목)"],
                    ["허가·신고 없이 지음(가목)"] if "가" in (검.get("위반유형") or []) else [])
        self.줄바꿈()
        x = self.항목("내용")
        self.선택(x, self.y, ["옥탑 증축", "층 증축", "베란다·발코니 확장", "마당·주차장에 증축", "근생→주택",
                           "세대(가구) 분할", "기타"])
        self.줄바꿈(18)
        행 = []
        for d in 검.get("동", []):
            for f in d.get("층별", []):
                if (f.get("위반면적") or 0):
                    행.append([str(f.get("층", "")), f.get("위반유형", ""), 숫자글(f.get("위반면적")), "", f.get("위반시점", ""), ""])
        while len(행) < 4:
            행.append(["", "", "", "", "", ""])
        self.표(["층·위치", "위반 내용", "말한 면적(㎡)", "실제 면적(실측·도면)", "다 지은 때(년·월)", "사진·도면"],
               [12, 26, 13, 17, 15, 13], 행[:5])
        self.글(좌 + 3, self.y - 1, "옥탑·증축 면적은 건축주 말과 실제가 자주 다르다. 도면·대장 기재 면적과 실측 계획을 함께 적는다.", 7.4, 색=보조)
        self.y -= 8

        self.섹션("4", "다 지은 때와 입증자료", "2023.12.31 당시 사실상 완공 (법 제3조①, 가이드: 불명확하면 보수적으로)")
        x = self.항목("사실상 완공")
        x = self.밑줄(x, self.y, 30, (값(검, "완공시기") or "")[:4]) + 2
        x = self.글(x, self.y, "년") + 4
        x = self.밑줄(x, self.y, 18, (값(검, "완공시기") or "")[5:7]) + 2
        x = self.글(x, self.y, "월") + 14
        x = self.글(x, self.y, "2023.12.31 이전:", 8.4) + 4
        self.선택(x, self.y, ["예", "아니오", "모름"])
        self.줄바꿈()
        자료 = 검.get("완공입증자료") or []
        x = self.항목("있는 자료")
        x = self.선택(x, self.y, ["재산세 고지서", "항공사진", "공과금 고지서", "전화·인터넷 개통", "택배 기록"],
                    [k for k in 자료])
        self.줄바꿈()
        self.선택(좌 + 47, self.y, ["시공 계약서·공사대금 영수증", "임대차계약서", "사진(날짜 있는)", "기타 ________"], 자료)
        self.줄바꿈()
        x = self.항목("근생→주택이면 주택으로 쓰기 시작한 때")
        self.밑줄(x, self.y, 90, 값(검, "근생주택사용시작"))
        self.y -= 8
        self.메모칸()
        self.쪽끝()

    def 쪽2(self):
        s = self.프로젝트
        검 = s.get("검토") or {}
        대 = 검.get("대지") or {}
        강 = 검.get("이행강제금") or {}
        self.글(좌, self.y, "특정건축물 상담카드 (2쪽)", 10, 굵게=True, 색=보조)
        x = 우 - 150
        self.글(x, self.y, "프로젝트번호", 8.2, 굵게=True)
        self.밑줄(x + 38, self.y, 110, 값(s, "프로젝트번호"))
        self.y -= 8

        self.섹션("5", "대지와 도로", "도로 3m·접도 2m (법 제6조①2호), 소방 특례 (영 제7조)")
        x = self.항목("대지 소유")
        소유 = 대.get("소유구분") or ""
        self.선택(x, self.y, ["자가", "타인 땅(사용승낙 필요)", "국공유지", "집합건물 공용부분(결의 필요)", "모름"],
                ["자가"] if 소유 == "자가" else [])
        self.줄바꿈()
        x = self.항목("앞 도로 폭 약")
        x = self.밑줄(x, self.y, 28, 숫자글(대.get("도로폭"))) + 2
        x = self.글(x, self.y, "m") + 6
        x = self.선택(x, self.y, ["3m 이상", "3m 미만", "모름"]) + 6
        x = self.항목("도로에 닿은 길이 약", x)
        x = self.밑줄(x, self.y, 28, 숫자글(대.get("접도길이"))) + 2
        x = self.글(x, self.y, "m") + 6
        self.선택(x, self.y, ["2m 이상", "2m 미만"])
        self.줄바꿈()
        x = self.항목("미달이면 소방 특례 단서")
        self.선택(x, self.y, ["4m 이상 도로가 30m 안", "소화전 20m 안", "공원·하천·광장 등에 접함"])
        self.줄바꿈()
        x = self.항목("이웃 땅 침범 의심")
        x = self.선택(x, self.y, ["없음", "있음(측량 필요)", "모름"]) + 10
        x = self.항목("일조 민원", x)
        self.선택(x, self.y, ["없음", "있음"])
        self.줄바꿈(16)

        self.섹션("6", "제외구역", "토지이음·세움터로 확인 (법 제3조②③, 영 제3조)")
        제 = 검.get("제외구역") or {}
        목록 = [("정비구역(재개발·재건축)", "정비구역"), ("도시개발구역", "도시개발구역"), ("도시·군계획시설 부지", "도시군계획시설"),
              ("개발제한구역", "개발제한구역"), ("군사시설 보호구역", "군사시설보호구역"), ("접도구역", "접도구역"),
              ("보전산지", "보전산지"), ("상습재해·환경정비구역", "상습재해구역")]
        for i, (이름, 키) in enumerate(목록):
            col = i % 2
            if col == 0 and i:
                self.줄바꿈(16)
            x = 좌 + 3 + col * (폭 / 2)
            x = self.글(x, self.y, 이름, 8.4) + 4
            x = max(x, 좌 + 3 + col * (폭 / 2) + 100)
            v = 제.get(키)
            self.선택(x, self.y, ["해당", "아님", "확인 전"],
                    ["해당"] if v is True else (["아님"] if v is False else []), 5)
        self.줄바꿈(16)
        self.글(좌 + 3, self.y, "정비구역·도시개발구역은 사업에 지장 없으면, 개발제한구역·군사시설은 지정 전 건축이면 가능할 수 있다.", 7.4, 색=보조)
        self.줄바꿈(13)

        self.섹션("7", "이행강제금과 과태료", "과태료 = 이행강제금 5회분 − 낸 금액, 5회 이상 부과면 없음 (법 제9조)")
        x = self.항목("부과 받은 적")
        횟수 = 강.get("부과횟수")
        x = self.선택(x, self.y, ["없음", "있음", "모름"],
                    (["없음"] if 횟수 == 0 and s.get("프로젝트번호") else (["있음"] if 횟수 else []))) + 8
        x = self.항목("부과 횟수", x)
        x = self.밑줄(x, self.y, 22, 횟수 if 횟수 else "") + 2
        x = self.글(x, self.y, "회") + 6
        self.선택(x, self.y, ["고지서·부과내역으로 확인", "건축주 기억"])
        self.줄바꿈()
        x = self.항목("1회분 금액")
        x = self.밑줄(x, self.y, 60, 숫자글(강.get("1회분금액"))) + 2
        x = self.글(x, self.y, "원") + 10
        x = self.항목("지금까지 낸 금액", x)
        x = self.밑줄(x, self.y, 60, 숫자글(강.get("납부액"))) + 2
        x = self.글(x, self.y, "원") + 10
        x = self.항목("밀린 금액", x)
        x = self.밑줄(x, self.y, 50, 숫자글(강.get("체납액"))) + 2
        self.글(x, self.y, "원")
        self.줄바꿈(16)
        self.글(좌 + 3, self.y, "\"매년 냈다\"고 하면 횟수를 구청 부과내역으로 꼭 확인. 밀린 금액이 있으면 1년 안 완납 조건부 사용승인 (법 제6조①4호).",
               7.4, 색=보조)
        self.줄바꿈(13)

        self.섹션("8", "그 밖에 걸리는 것")
        x = self.항목("예전 양성화법으로 사용승인 받은 적")
        x = self.선택(x, self.y, ["없음", "있음 → 그 뒤 소유자 바뀜", "있음 → 안 바뀜(제외)"])
        self.줄바꿈()
        x = self.항목("세대(가구) 수를 늘린 공사")
        x = self.선택(x, self.y, ["없음", "있음(피난·방화 보강, 주차장 검토)"]) + 8
        x = self.항목("전세사기 피해주택", x)
        self.선택(x, self.y, ["아님", "맞음(결정문)"])
        self.줄바꿈()
        x = self.항목("다른 법 위반(주차·정화조·이격 등)")
        self.선택(x, self.y, ["없음", "있음 → 사용승인 뒤에도 남음을 안내"])
        self.줄바꿈(16)

        self.섹션("9", "예비 판단과 다음 일정", "상담 뒤 가능여부검토.py로 다시 확인")
        x = self.항목("예비 판단")
        판 = 값(s, "판정.결과")
        self.선택(x, self.y, ["가능", "조건부 가능", "확인 필요", "불가"], [판] if 판 else [])
        self.줄바꿈()
        x = self.항목("걸리는 점")
        self.밑줄(x, self.y, 우 - x - 3, 값(s, "판정.사유"))
        self.줄바꿈()
        self.밑줄(좌 + 3, self.y, 폭 - 6)
        self.줄바꿈()
        x = self.항목("예상 과태료")
        x = self.밑줄(x, self.y, 80, 숫자글(값(검, "예상과태료"))) + 2
        x = self.글(x, self.y, "원") + 12
        x = self.항목("다음 연락·현장 방문", x)
        self.밑줄(x, self.y, 우 - x - 3)
        self.줄바꿈(16)

        self.섹션("10", "건축주께 받을 서류", "안내한 것에 표시")
        서류 = ["신분증 사본", "이행강제금 고지서·납부 영수증(또는 구청 부과내역)", "완공 입증자료(위 4번)",
              "타인 땅 사용승낙서 / 집합건물 결의서", "전세사기 피해자 결정문", "세움터 신고용 공동인증서 또는 위임장"]
        for i, t in enumerate(서류):
            col = i % 2
            if col == 0 and i:
                self.줄바꿈(16)
            x = 좌 + 3 + col * (폭 / 2)
            x = self.상자(x, self.y)
            self.글(x, self.y, t, 8.2)
        self.줄바꿈(17)
        self.글(좌 + 3, self.y, "사무소가 뗄 것: 건축물대장, 토지대장, 지적도, 토지이용계획(토지이음). "
                               "용역비는 국민주택규모 이하라도 부가세 과세 (국세청 사전-2026-법규부가-1650).", 7.4, 색=보조)
        self.y -= 10
        self.메모칸("메모 (위치도·약도)")
        self.쪽끝()


def main(argv=None):
    p = argparse.ArgumentParser(description="특정건축물 상담카드 PDF")
    p.add_argument("출력", help="PDF 저장 경로")
    p.add_argument("--프로젝트기록", help="아는 값을 미리 채울 프로젝트기록.json")
    p.add_argument("--사무소정보", help="머리에 넣을 사무소정보.json")
    p.add_argument("--font", help="한글 글꼴 경로(.ttf/.ttc)")
    p.add_argument("--font-bold", help="굵은 한글 글꼴 경로")
    a = p.parse_args(argv)

    def 읽기(path):
        if not path:
            return {}
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if "사건번호" in d:   # v0.1.0 기록
            d.setdefault("프로젝트번호", d.pop("사건번호"))
        return d

    프로젝트, 사무소 = 읽기(a.프로젝트기록), 읽기(a.사무소정보)
    보통, 굵게, 설명 = 글꼴_등록(a.font, a.font_bold)
    os.makedirs(os.path.dirname(os.path.abspath(a.출력)), exist_ok=True)
    c = 글자캔버스(a.출력, pagesize=A4)
    c.setTitle("특정건축물 상담카드")
    c.setAuthor(사무소.get("사무소명") or "yangseonghwa")
    k = 카드(c, 보통, 굵게, 프로젝트, 사무소)
    k.머리()
    k.쪽1()
    k.쪽2()
    c.save()
    json.dump({"출력": a.출력, "쪽수": 2, "글꼴": 설명, "미리채움": bool(프로젝트)}, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
