#!/usr/bin/env python3
"""특정건축물 정리 설계·현장조사 용역계약서(2쪽) 작성기

사용법:
  python3 계약서작성.py <사건기록.json> <사무소정보.json> <출력.docx> [--font 맑은 고딕] [--check]

- 사건기록.json: 상담(1~2단계)·가능여부 검토(3단계)에서 모은 값과 계약(4단계) 조건
- 사무소정보.json: 건축사사무소 고정 정보(한 번 만들어 두고 계속 사용)
- 값이 없는 칸은 손으로 쓸 수 있게 빈칸으로 남기고, 남은 빈칸과 경고를 출력한다.
- --check: 계약서를 만들지 않고 빈칸·경고만 출력한다.
"""
import json
import sys
import argparse
from datetime import date

# ---------------------------------------------------------------- 법정 기준
신고기간_만료 = date(2028, 6, 16)          # 법 부칙 제2조, 영 제4조
완공_기준일 = date(2023, 12, 31)            # 법 제3조①
위반구분_목록 = ["신축", "증축", "개축", "재축", "이전", "대수선", "용도변경", "기타"]
주용도_목록 = ["단독", "다가구", "다세대", "근생(주택)"]
추가업무_목록 = ["측량(현황·경계)", "구조안전 검토", "소방 협의자료(영 제7조)",
               "피난·방화 등 보강설계(법 제6조①3호)", "주차장 설치계획",
               "집합건물 결의·사용승낙 서류 작성 지원"]
지불_시기 = [("계약 시", "착수"),
           ("특정건축물신고 접수 시", "현장조사서·설계도서 제출"),
           ("사용승인신청 접수 시", "심의 통과 후")]


# ---------------------------------------------------------------- 값 도우미
def 한글금액(n):
    """3300000 -> 삼백삼십만"""
    n = int(n)
    if n == 0:
        return "영"
    digits = "영일이삼사오육칠팔구"
    small = ["", "십", "백", "천"]
    big = ["", "만", "억", "조"]
    out = []
    for bi in range(len(big)):
        chunk = n % 10000
        n //= 10000
        if chunk:
            s = ""
            for si in range(4):
                d = chunk % 10
                chunk //= 10
                if d:
                    s = digits[d] + small[si] + s
            out.insert(0, s + big[bi])
        if n == 0:
            break
    return "".join(out)


def 원(n):
    return f"{int(n):,}"


def 날짜(s):
    if not s:
        return None
    parts = [int(x) for x in str(s).replace(".", "-").split("-") if x.strip()]
    if len(parts) == 2:
        parts.append(1)
    return date(*parts)


def 날짜글(s, 빈="      년    월    일"):
    d = 날짜(s)
    return f"{d.year}년 {d.month:>2}월 {d.day:>2}일" if d else 빈


def 면적(v):
    if v in (None, ""):
        return None
    return f"{float(v):,.2f}".rstrip("0").rstrip(".")


class 입력:
    def __init__(self, case, office):
        self.c = case
        self.o = office
        self.빈칸 = []
        self.경고 = []

    def get(self, path, label=None, required=True):
        cur = {"사건": self.c, "사무소": self.o}
        for k in path.split("."):
            if isinstance(cur, dict) and cur.get(k) not in (None, "", []):
                cur = cur[k]
            else:
                if required:
                    self.빈칸.append(label or path)
                return None
        return cur

    def txt(self, path, label=None, blank="", fmt=None, required=True):
        v = self.get(path, label, required)
        if v is None:
            return blank
        return fmt(v) if fmt else str(v)


def 체크(selected, options, 기타값=None):
    sel = set(selected or [])
    parts = []
    for o in options:
        mark = "■" if o in sel else "□"
        if o == "기타":
            parts.append(f"{mark}기타({기타값 or '        '})")
        else:
            parts.append(f"{mark}{o}")
    return " ".join(parts)


# ---------------------------------------------------------------- 검사
def 검사(v):
    c = v.c
    b = c.get("건축물", {})
    k = c.get("계약", {})

    위반 = b.get("위반구분") or []
    if isinstance(위반, str):
        위반 = [위반]
        b["위반구분"] = 위반
    if len(위반) > 1:
        v.경고.append("위반구분이 2개 이상입니다. 세움터 신고서에는 하나만 고르며 저장 후 수정할 수 없으니 주된 위반구분을 확정하세요.")
    for x in 위반:
        if x not in 위반구분_목록:
            v.경고.append(f"위반구분 '{x}'는 목록({', '.join(위반구분_목록)})에 없습니다.")

    if b.get("주용도") and b["주용도"] not in 주용도_목록:
        v.경고.append(f"주용도 '{b['주용도']}'는 목록({', '.join(주용도_목록)})에 없습니다.")

    d = 날짜(b.get("완공시기"))
    if d and d > 완공_기준일:
        v.경고.append(f"사실상 완공시기({b['완공시기']})가 2023.12.31 이후입니다. 법 제3조① 적용대상이 아닙니다.")

    연 = b.get("연면적")
    용도 = b.get("주용도")
    if 연:
        if 용도 == "다가구" and 연 > 660:
            v.경고.append(f"다가구 연면적 {연}㎡가 660㎡를 넘습니다(법 제3조①3호).")
        if 용도 == "단독" and 연 > 330:
            v.경고.append(f"단독주택 연면적 {연}㎡가 330㎡를 넘습니다(법 제3조①2호).")
        elif 용도 == "단독" and 연 > 165:
            v.경고.append(f"단독주택 연면적 {연}㎡가 165㎡를 넘습니다. 해당 지자체 조례가 330㎡까지 허용하는지 확인하세요(부칙 제4조).")
    초과 = b.get("85초과세대")
    if 초과 not in (None, "", "없음", 0, "0"):
        v.경고.append(f"85㎡ 초과 세대({초과})는 대상에서 빠집니다(법 제3조①1호). 용역 범위와 금액에 반영했는지 확인하세요.")

    판정 = c.get("판정", {}).get("결과")
    if 판정 == "불가":
        v.경고.append("3단계 가능여부 판정이 '불가'입니다. 계약 전에 건축주에게 사유를 설명하세요.")
    elif 판정 == "조건부 가능":
        v.경고.append("3단계 판정이 '조건부 가능'입니다. 조건(예: 사용승낙서 확보)을 특약사항에 적는 것을 권합니다.")

    끝 = 날짜(k.get("기간_끝"))
    if 끝 and 끝 > 신고기간_만료:
        v.경고.append(f"용역기간 종료일({k['기간_끝']})이 신고기간 만료일 2028.6.16보다 늦습니다. 신고 접수는 2028.6.16까지 마쳐야 합니다.")
    시작 = 날짜(k.get("기간_시작"))
    if 시작 and 끝 and 끝 < 시작:
        v.경고.append("용역기간 종료일이 시작일보다 앞섭니다.")

    지불 = k.get("지불비율")
    if 지불:
        if len(지불) != 3:
            v.경고.append("지불비율은 [계약 시, 신고 접수 시, 사용승인신청 접수 시] 3개 값이어야 합니다.")
        elif sum(지불) != 100:
            v.경고.append(f"지불비율 합계가 {sum(지불)}%입니다. 100%가 되도록 고치세요.")


def 지불금액(total, ratios):
    if not total or not ratios or len(ratios) != 3 or sum(ratios) != 100:
        return [None, None, None]
    amts = [int(total * r / 100) // 1000 * 1000 for r in ratios[:2]]
    amts.append(int(total) - sum(amts))
    return amts


# ---------------------------------------------------------------- 문서 작성
def build(v, out, FONT):
    from docx import Document
    from docx.shared import Pt, Mm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    BASE = 9.5
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin = sec.bottom_margin = Mm(12)
    sec.left_margin = sec.right_margin = Mm(15)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(BASE)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1.0

    def run(p, text, bold=False, size=None, color=None):
        r = p.add_run(text)
        r.bold = bold
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        r.font.name = FONT
        r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        return r

    def para(text="", bold=False, size=None, align=None, after=0, before=0, indent=None, hanging=None):
        p = doc.add_paragraph()
        if text:
            run(p, text, bold, size)
        if align is not None:
            p.alignment = align
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.space_before = Pt(before)
        if indent is not None:
            p.paragraph_format.left_indent = Mm(indent)
        if hanging is not None:
            p.paragraph_format.first_line_indent = Mm(-hanging)
        return p

    def shade(cell, fill):
        s = OxmlElement("w:shd")
        s.set(qn("w:val"), "clear")
        s.set(qn("w:color"), "auto")
        s.set(qn("w:fill"), fill)
        cell._element.get_or_add_tcPr().append(s)

    def table(rows, widths, header_cols=(), header_rows=(), size=None, merges=(), min_h=None):
        t = doc.add_table(rows=len(rows), cols=len(widths))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        tblPr = t._element.tblPr
        m = OxmlElement("w:tblCellMar")
        for k, val in (("top", 20), ("bottom", 20), ("left", 60), ("right", 60)):
            e = OxmlElement(f"w:{k}")
            e.set(qn("w:w"), str(val))
            e.set(qn("w:type"), "dxa")
            m.append(e)
        tblPr.append(m)
        lay = OxmlElement("w:tblLayout")
        lay.set(qn("w:type"), "fixed")
        tblPr.append(lay)
        for (r1, c1, r2, c2) in merges:
            t.cell(r1, c1).merge(t.cell(r2, c2))
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                if val is None:
                    continue
                cell = t.cell(i, j)
                hdr = j in header_cols or i in header_rows
                cell.text = ""
                p = cell.paragraphs[0]
                for li, line in enumerate(str(val).split("\n")):
                    if li:
                        p = cell.add_paragraph()
                    run(p, line, hdr, size)
                    if hdr:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if hdr:
                    shade(cell, "EDEDED")
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Mm(w)
            if min_h:
                row.height = Mm(min_h)
                row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for j, gc in enumerate(t._element.tblGrid.findall(qn("w:gridCol"))):
            gc.set(qn("w:w"), str(int(widths[j] * 56.7)))
        return t

    def article(title, body=None, items=()):
        p = para(before=2.5)
        run(p, title + " ", bold=True)
        if body:
            run(p, body)
        for it in items:
            para(it, indent=3.5, hanging=3.5)

    c, b, k = v.c, v.c.get("건축물", {}), v.c.get("계약", {})
    T = v.txt

    # ---------------- PAGE 1 ----------------
    p = para(align=WD_ALIGN_PARAGRAPH.CENTER, after=1)
    run(p, "특정건축물 정리 설계·현장조사 용역계약서", bold=True, size=15)
    p = para(align=WD_ALIGN_PARAGRAPH.CENTER, after=5)
    run(p, "「특정건축물 정리에 관한 특별조치법」(법률 제21820호) 신고·사용승인용  ·  「건축물의 설계표준계약서」(국토교통부 고시) 준용",
        size=7.5, color="555555")

    para("1. 대상 건축물", bold=True, after=1)
    위반 = v.get("사건.건축물.위반구분", "위반구분") or []
    허가 = v.get("사건.건축물.허가신고여부", "허가·신고 여부")
    용도 = v.get("사건.건축물.주용도", "주용도")
    지하 = T("사건.건축물.지하층수", "지하 층수", "   ")
    지상 = T("사건.건축물.지상층수", "지상 층수", "   ")
    구조 = T("사건.건축물.구조", "구조")
    완공 = v.get("사건.건축물.완공시기", "사실상 완공시기")
    완공글 = (f"{날짜(완공).year}년 {날짜(완공).month}월" if 완공 else "        년      월") + " (2023.12.31 이전)"
    table([
        ["건축물 명칭", T("사건.건축물.명칭", required=False), "대지위치", T("사건.건축물.대지위치", "대지위치")],
        ["위반구분", 체크(위반, 위반구분_목록, b.get("위반구분_기타")) +
         "\n※ 세움터 신고서 저장 후 위반구분은 수정할 수 없으므로 계약 시 확인한다.", None, None],
        ["허가·신고 여부", f"{'■' if 허가 == '해당' else '□'} 해당(사용승인 미취득)\n{'■' if 허가 == '미해당' else '□'} 미해당(무허가·무신고)",
         "주용도", 체크([용도] if 용도 else [], 주용도_목록)],
        ["대지면적", f"{T('사건.건축물.대지면적', '대지면적', '                    ', 면적)} ㎡",
         "연면적\n(위반부분 포함)", f"{T('사건.건축물.연면적', '연면적', '                    ', 면적)} ㎡"],
        ["층수 / 구조", f"지하 {지하}층 / 지상 {지상}층 / {구조}",
         "세대·가구·호수", f"{T('사건.건축물.세대수', '세대·가구·호수', '            ')}  (85㎡ 초과 세대: {T('사건.건축물.85초과세대', required=False, blank='    ')})"],
        ["사실상 완공시기", 완공글, "동수", f"{T('사건.건축물.동수', '동수', '      ')} 동"],
    ], [26, 64, 26, 64], header_cols=(0, 2), merges=[(1, 1, 1, 3)], min_h=7)

    para("2. 용역의 범위 (해당 항목에 √, 기본업무는 계약금액에 포함)", bold=True, before=5, after=1)
    보완 = T("사건.계약.보완대응횟수", "심의 보완 대응 횟수", "    ")
    추가 = k.get("추가업무") or []
    기타추가 = [x for x in 추가 if x not in 추가업무_목록]
    추가행1 = "  ".join(("■ " if o in 추가 else "□ ") + o for o in 추가업무_목록[:4])
    추가행2 = "  ".join(("■ " if o in 추가 else "□ ") + o for o in 추가업무_목록[4:])
    추가행2 += f"  {'■' if 기타추가 else '□'} 기타({', '.join(기타추가) if 기타추가 else '                    '})"
    table([
        ["구분", "업무 내용", "근거", "√"],
        ["기본", "① 상담 및 대상 여부 사전검토(적용대상·제외구역·주거용 50%·면적기준·완공시점·대지·도로)", "법 제3조, 제6조", "■"],
        ["기본", "② 현장조사 및 현장조사서 작성(현장사진 포함, 건축사 서명)", "영 별지 제2호", "■"],
        ["기본", "③ 설계도서 작성: 배치도·평면도·입면도·단면도(무허가는 전체, 사용승인 미취득은 허가·신고와 다르게 시공한 부분)", "영 제6조②", "■"],
        ["기본", f"④ 세움터 특정건축물신고 대리 접수 및 건축위원회 심의 보완 대응({보완}회까지)", "법 제4조, 영 별지 제1호", "■"],
        ["기본", "⑤ 세움터 특정건축물사용승인신청 대리 접수", "법 제6조", "■"],
        ["추가", 추가행1 + "\n" + 추가행2, "별도 협의", "■" if 추가 else "□"],
    ], [12, 120, 38, 10], header_rows=(0,), size=9)

    para("3. 계약금액 및 지불방법", bold=True, before=5, after=1)
    total = v.get("사건.계약.계약금액", "계약금액")
    if total:
        para(f"계약금액: 금 {한글금액(total)}원정 (₩{원(total)}), 부가가치세 별도", after=1, indent=2)
    else:
        para("계약금액: 금                                  원정 (₩                          ), 부가가치세 별도", after=1, indent=2)
    ratios = v.get("사건.계약.지불비율", "지불비율")
    amts = 지불금액(total, ratios)
    rows = [["지불 시기", "비율", "지불 금액", "비고"]]
    for i, (시기, 비고) in enumerate(지불_시기):
        r = f"{ratios[i]}%" if ratios and len(ratios) == 3 else "    %"
        a = f"금 {원(amts[i])} 원" if amts[i] is not None else "금                     원"
        rows.append([시기, r, a, 비고])
    rows.append(["계", "100%", f"금 {원(total)} 원" if total else "금                     원", "부가가치세 별도"])
    table(rows, [44, 18, 58, 60], header_rows=(0,), size=9)
    para("※ 과태료(이행강제금 5회분 − 기납부액), 주차장 설치비 또는 납부금, 측량·시험비, 각종 수수료 및 추가업무 대가는 위 금액에 포함되지 않는다.",
         size=7.5, before=1)

    para("4. 용역기간", bold=True, before=5, after=1)
    s = 날짜글(v.get("사건.계약.기간_시작", "용역기간 시작일"))
    e = 날짜글(v.get("사건.계약.기간_끝", "용역기간 종료일"))
    para(f"{s} ~ {e} (특정건축물 신고기간 만료일 2028. 6. 16. 이전에 신고가 접수되도록 한다)", indent=2)

    para("5. 특약사항", bold=True, before=5, after=1)
    특약 = list(k.get("특약") or [])
    if k.get("사전검토비용"):
        특약.insert(0, f"일반조건 제2조제3항의 상담·검토 비용은 금 {원(k['사전검토비용'])}원으로 한다.")
    table([["\n".join(f"{i + 1}. {x}" for i, x in enumerate(특약))]], [180], min_h=16, size=9)

    p = para(before=6, after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    run(p, "“갑”과 “을”은 이 계약서와 뒤쪽 일반조건에 따라 신의성실의 원칙으로 계약을 체결하고, 각 1부씩 보관한다.")
    계약일 = v.get("사건.계약.계약일", "계약일")
    para(날짜글(계약일, "20      년      월      일"), align=WD_ALIGN_PARAGRAPH.CENTER, after=4, bold=True)

    서명 = "        (서명 또는 인)"
    인 = "    (인)"
    갑성명 = T("사건.건축주.성명", "건축주 성명")
    사무소 = T("사무소.사무소명", "사무소명")
    건축사 = T("사무소.건축사", "건축사 성명")
    자격 = T("사무소.자격번호", "건축사 자격번호")
    사업자 = T("사무소.사업자등록번호", "사무소 사업자등록번호")
    table([
        ["건축주(소유자) “갑”", None, "건축사 “을”", None],
        ["성명(법인명)", f"{갑성명}{인}" if 갑성명 else 서명, "사무소 / 건축사", f"{사무소} / {건축사}{인}" if (사무소 or 건축사) else 서명],
        ["생년월일\n(사업자번호)", T("사건.건축주.생년월일", "건축주 생년월일"), "자격번호 /\n사업자등록번호", f"{자격} / {사업자}" if (자격 or 사업자) else ""],
        ["주소", T("사건.건축주.주소", "건축주 주소"), "사무소 주소", T("사무소.주소", "사무소 주소")],
        ["전화번호", T("사건.건축주.전화번호", "건축주 전화번호"), "전화번호", T("사무소.전화번호", "사무소 전화번호")],
    ], [26, 64, 26, 64], header_cols=(0, 2), header_rows=(0,), merges=[(0, 0, 0, 1), (0, 2, 0, 3)], min_h=8.5)

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ---------------- PAGE 2 ----------------
    p = para(align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    run(p, "일 반 조 건", bold=True, size=12)
    for 제목, 본문, 항 in 일반조건:
        article(제목, 본문, 항)

    doc.save(out)


일반조건 = [
    ("제1조(목적)", "이 계약은 건축주 또는 소유자(이하 “갑”)가 「건축사법」 제23조에 따라 업무신고한 건축사(이하 “을”)에게 "
     "「특정건축물 정리에 관한 특별조치법」(이하 “법”) 제4조에 따른 신고와 제6조에 따른 사용승인에 필요한 업무를 위탁하면서 "
     "서로의 권리와 의무를 정한다.", []),
    ("제2조(대상 여부 사전검토와 설명)", None, [
        "① “을”은 현장조사 전에 “갑”이 제공한 자료로 법 제3조의 적용대상·제외 여부와 법 제6조의 사용승인 기준 충족 가능성을 검토하여 “갑”에게 설명한다.",
        "② “을”은 예상 과태료(법 제9조), 부설주차장 추가설치 해당 여부(법 제7조), 법은 건축법 위반만 정리하며 다른 법령 위반은 남는다는 점을 “갑”에게 알린다.",
        "③ 사전검토 결과 대상이 아니라고 판단되면 “갑”은 계약을 해제할 수 있으며, “을”은 이미 받은 대가 중 상담·검토 비용으로 특약에서 정한 금액을 공제한 나머지를 돌려준다.",
    ]),
    ("제3조(“갑”의 자료 제공과 협조)", None, [
        "① “갑”은 다음 자료를 지체 없이 제공하며, 그 수집을 “을”에게 위탁하는 경우 실비를 부담한다.",
        "  1. 대지 소유 또는 사용권 증명(토지대장, 사용승낙서, 집합건물법 제15조제1항 결의서 등)",
        "  2. 2023. 12. 31. 이전 사실상 완공 입증자료(재산세 고지서, 항공사진, 공과금 고지서, 시공계약서·대금영수증 등)",
        "  3. 이행강제금 부과·납부 내역, 기존 허가·신고 도서 및 건축물대장, 그 밖에 업무에 필요한 자료",
        "② “갑”은 현장조사를 위한 출입과 세대 내부 확인에 협조하고, 세움터 대리 접수에 필요한 위임 및 본인 확인에 응한다.",
        "③ “갑”이 제공한 자료가 사실과 달라 생긴 결과에 대하여 “을”은 책임을 지지 아니한다.",
    ]),
    ("제4조(“을”의 업무 수행)", None, [
        "① “을”은 직접 현장을 조사하여 사실대로 현장조사서를 작성하고, 설계도서는 「건축법」 제23조제2항에 따른 설계도서 작성기준을 따른다.",
        "② “을”은 신고서·현장조사서·설계도서의 면적, 위반내용, 위반시점이 서로 일치하도록 작성하고 그 사본(전자파일 포함)을 “갑”에게 제공한다.",
        "③ “을”은 허가권자 또는 건축위원회의 보완 요구에 성실히 대응한다. 다만, 계약서에서 정한 횟수를 넘거나 보강설계·추가조사가 필요한 경우에는 협의하여 대가를 정한다.",
        "④ “을”은 「건축법」 제67조에 따른 관계전문기술자의 협력이 필요한 경우를 제외하고는 “갑”의 승낙 없이 업무를 제3자에게 맡기지 아니한다.",
    ]),
    ("제5조(대가의 조정)", "현장조사 결과 대상 면적이 계약 시보다 10% 이상 증감하거나, “갑”의 요구 또는 허가권자의 요구로 설계도서를 다시 작성하는 경우에는 "
     "“갑”과 “을”이 협의하여 대가를 조정하고 최종 지불 시 정산한다.", []),
    ("제6조(결과의 비보장과 정산)", None, [
        "① 사용승인 여부, 조건부 사용승인, 과태료 부과는 허가권자와 건축위원회의 권한이며 “을”은 그 결과를 보장하지 아니한다.",
        "② “을”의 귀책사유 없이 대상 제외, 심의 부결, 신고 반려 등으로 업무가 끝나는 경우 “갑”은 이미 수행된 단계까지의 대가를 지불한다. "
        "“을”의 귀책사유로 업무가 중단된 경우 “을”은 받은 대가 중 수행하지 않은 부분을 돌려준다.",
    ]),
    ("제7조(신고기한과 이행지체)", None, [
        "① “을”은 법 부칙에 따른 신고기간(2028. 6. 16.까지) 안에 신고가 접수되도록 업무를 수행한다. “갑”의 자료 제공 지연으로 기간이 지난 경우 “을”은 책임을 지지 아니한다.",
        "② “을”이 약정기간 안에 업무를 마치지 못한 경우 지체일수 1일마다 계약금액의 2.5/1000을 지체상금으로 하며, 천재지변이나 “갑”의 사유(자료 지연, 요구 변경 등) 또는 허가권자의 처리 지연으로 늦어진 기간은 제외한다.",
    ]),
    ("제8조(계약의 해제·해지)", None, [
        "① 상대방이 계약상 의무를 이행하지 아니하거나, 승낙 없이 권리·의무를 양도하거나, 사망·파산 등으로 계약 이행이 불가능한 경우에는 14일 전에 서면으로 통지하고 계약을 해제·해지할 수 있다.",
        "② 해제·해지 시에는 이미 수행한 업무의 대가를 정산하며, 이와 별도로 귀책 있는 당사자에게 손해배상을 청구할 수 있다.",
    ]),
    ("제9조(“을”의 면책)", "“을”은 다음의 경우 책임을 지지 아니한다. 1. “갑”이 대가 지불을 늦추거나 요구사항을 바꾸어 생긴 지연·손해 "
     "2. 신고 후 관계 법령·조례가 바뀌어 작성한 도서를 쓸 수 없게 된 경우 3. 사용승인 후에도 남는 다른 법령(주차장법, 국토계획법, 민법 등) 위반 4. 천재지변 등 불가항력", []),
    ("제10조(저작권·비밀·개인정보)", "설계도서의 저작권은 “을”에게 있으며, “갑”은 이 건축물의 신고·사용승인·건축물대장 정리와 매매·임대 목적에 한하여 사용할 수 있다. "
     "“갑”과 “을”은 업무 중 알게 된 상대방의 비밀을 누설하지 아니하며, “을”은 “갑”의 개인정보를 이 업무 목적으로만 이용한다.", []),
    ("제11조(분쟁의 해결)", "분쟁은 협의로 해결하고, 협의되지 않으면 「건축법」 제88조에 따른 건축분쟁전문위원회의 조정에 따르며, 이에 불복하는 경우 대상 건축물 소재지 관할법원의 판결에 따른다.", []),
    ("제12조(통지 및 그 밖의 사항)", "계약에 관한 통지는 서면(전자우편·문자 포함)으로 한다. 이 계약에서 정하지 않은 사항은 「건축물의 설계표준계약서」(국토교통부 고시)와 관계 법령에 따르고, "
     "필요한 경우 앞쪽 특약사항으로 정한다.", []),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("office")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--font", default="맑은 고딕")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    with open(a.case, encoding="utf-8") as f:
        case = json.load(f)
    office = {}
    if a.office and a.office != "-":
        with open(a.office, encoding="utf-8") as f:
            office = json.load(f)
    v = 입력(case, office)
    검사(v)
    if a.check or not a.out:
        # 빈칸 목록을 얻기 위해 임시로 그려 본다
        import tempfile, os
        tmp = tempfile.NamedTemporaryFile(suffix=".docx", delete=False).name
        build(v, tmp, a.font)
        os.unlink(tmp)
    else:
        build(v, a.out, a.font)
    print(json.dumps({"출력": None if a.check else a.out,
                      "남은_빈칸": list(dict.fromkeys(v.빈칸)),
                      "경고": v.경고}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
