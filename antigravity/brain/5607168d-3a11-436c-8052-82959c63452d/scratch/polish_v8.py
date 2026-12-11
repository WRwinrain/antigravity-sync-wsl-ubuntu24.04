import copy
import re
import shutil
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"

DOCX_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v8.docx"
BACKUP_PATH = "/home/winrain/.gemini/antigravity/brain/5607168d-3a11-436c-8052-82959c63452d/scratch/backup_v8_before_polish.docx"


# 명사형/불완전 종결 -> 자연스러운 '~함.' / '~임.' / '~됨.' 변환 규칙 (긴 패턴 우선)
ENDING_RULES = [
    # 이미 음슴체인데 마침표 없는 경우
    (r"(함|임|됨|음|보임|있음|없음|어려움|맞춤|높음|낮음|많음|적음|큼|못함)$", r"\1."),
    # 괄호로 끝나는 경우: 괄호 앞에 이미 음슴체가 있으면 괄호 뒤에 마침표만 추가
    (r"(함|임|됨|음|보임|있음|없음|어려움|맞춤|높음|낮음|못함)(\s*\([^()]+\))$", r"\1\2."),
    # 괄호로 끝나는 특정 명사형 패턴
    (r"수행(\s*\([^()]+\))$", r"수행함\1."),
    (r"미수행(\s*\([^()]+\))$", r"미수행함\1."),
    (r"확인(\s*\([^()]+\))$", r"확인함\1."),
    (r"가능(\s*\([^()]+\))$", r"가능함\1."),
    (r"필요(\s*\([^()]+\))$", r"필요함\1."),
    (r"기대(\s*\([^()]+\))$", r"기대됨\1."),
    (r"제외(\s*\([^()]+\))$", r"제외함\1."),
    (r"포함(\s*\([^()]+\))$", r"포함함\1."),
    (r"적용(\s*\([^()]+\))$", r"적용함\1."),
    (r"검토(\s*\([^()]+\))$", r"검토함\1."),
    (r"비교(\s*\([^()]+\))$", r"비교함\1."),
    (r"예정(\s*\([^()]+\))$", r"예정임\1."),
    (r"참조(\s*\([^()]+\))$", r"참조함\1."),
    (r"중점(\s*\([^()]+\))$", r"중점을 둠\1."),
    (r"달성(\s*\([^()]+\))$", r"달성함\1."),
    (r"진행(\s*\([^()]+\))$", r"진행함\1."),
    (r"부재(\s*\([^()]+\))$", r"부재함\1."),
    (r"존재(\s*\([^()]+\))$", r"존재함\1."),
    (r"확보(\s*\([^()]+\))$", r"확보함\1."),
    (r"구축(\s*\([^()]+\))$", r"구축함\1."),
    (r"선정(\s*\([^()]+\))$", r"선정함\1."),
    (r"사용(\s*\([^()]+\))$", r"사용함\1."),
    (r"검증(\s*\([^()]+\))$", r"검증함\1."),
    (r"복원(\s*\([^()]+\))$", r"복원함\1."),
    (r"산출(\s*\([^()]+\))$", r"산출함\1."),
    (r"생성(\s*\([^()]+\))$", r"생성함\1."),
    (r"요약(\s*\([^()]+\))$", r"요약함\1."),
    (r"절감(\s*\([^()]+\))$", r"절감함\1."),
    (r"채택(\s*\([^()]+\))$", r"채택함\1."),
    (r"기록(\s*\([^()]+\))$", r"기록함\1."),
    (r"추정(\s*\([^()]+\))$", r"추정함\1."),
    (r"결합(\s*\([^()]+\))$", r"결합함\1."),
    (r"판단(\s*\([^()]+\))$", r"판단됨\1."),
    (r"분석(\s*\([^()]+\))$", r"분석함\1."),
    (r"개선(\s*\([^()]+\))$", r"개선됨\1."),
    (r"유지(\s*\([^()]+\))$", r"유지함\1."),
    # 일반 명사형 종결
    (r"미수행$", "미수행함."),
    (r"수행$", "수행함."),
    (r"기록$", "기록함."),
    (r"참조$", "참조함."),
    (r"요약$", "요약함."),
    (r"중점$", "중점을 둠."),
    (r"검토$", "검토함."),
    (r"확보$", "확보함."),
    (r"선정$", "선정함."),
    (r"예상$", "예상함."),
    (r"파악$", "파악함."),
    (r"작용$", "작용함."),
    (r"저하$", "저하됨."),
    (r"폭증$", "폭증함."),
    (r"급증$", "급증함."),
    (r"증폭$", "증폭됨."),
    (r"발생$", "발생함."),
    (r"가능$", "가능함."),
    (r"불가$", "어려움."),
    (r"곤란$", "곤란함."),
    (r"확인$", "확인함."),
    (r"필요$", "필요함."),
    (r"기대$", "기대됨."),
    (r"미달$", "미달함."),
    (r"상회$", "상회함."),
    (r"결정$", "결정함."),
    (r"재구성$", "재구성함."),
    (r"제시$", "제시함."),
    (r"추정$", "추정함."),
    (r"유지$", "유지함."),
    (r"비교$", "비교함."),
    (r"적용$", "적용함."),
    (r"포함$", "포함함."),
    (r"제외$", "제외함."),
    (r"증가$", "증가함."),
    (r"감소$", "감소함."),
    (r"개선$", "개선됨."),
    (r"존재$", "존재함."),
    (r"부재$", "부재함."),
    (r"해결$", "해결함."),
    (r"달성$", "달성함."),
    (r"생성$", "생성함."),
    (r"복원$", "복원함."),
    (r"결합$", "결합함."),
    (r"향상$", "향상됨."),
    (r"예정$", "예정임."),
    (r"진행$", "진행함."),
    (r"판단$", "판단됨."),
    (r"산출$", "산출함."),
    (r"구축$", "구축함."),
    (r"채택$", "채택함."),
    (r"제공$", "제공함."),
    (r"변환$", "변환함."),
    (r"제한$", "제한됨."),
    (r"절감$", "절감함."),
    (r"검증$", "검증함."),
    (r"보고$", "보고됨."),
    (r"충족$", "충족함."),
    (r"우선$", "우선함."),
    (r"수준$", "수준임."),
    (r"대역$", "대역임."),
    (r"특성$", "특성임."),
    (r"센서$", "센서임."),
    (r"목적$", "목적임."),
    (r"한계$", "한계가 있음."),
    (r"이슈$", "이슈가 있음."),
    (r"기준값 오차$", "기준값 오차가 발생함."),
    (r"목적 수행$", "목적으로 수행함."),
    (r"우선 검토$", "우선 검토함."),
    (r"강화$", "강화함."),
    (r"완화$", "완화함."),
    (r"확대$", "확대됨."),
    (r"축소$", "축소함."),
    (r"병행$", "병행함."),
    (r"선행$", "선행함."),
    (r"활용$", "활용함."),
    (r"사용$", "사용함."),
    (r"통합$", "통합함."),
    (r"구분$", "구분함."),
    (r"정리$", "정리함."),
    (r"분석$", "분석함."),
    (r"평가$", "평가함."),
    (r"설계$", "설계함."),
    (r"고려$", "고려함."),
    (r"반영$", "반영함."),
    (r"목표$", "목표임."),
    (r"방식$", "방식임."),
    (r"기준$", "기준임."),
]

SKIP_PREFIXES = (
    "• 카메라·렌즈:",
    "• 촬영 거리:",
    "• 촬영 각도:",
    "• 대상 물체·배경:",
    "• 실제 계산 수식:",
    "• 기존 논문 제시 성능:",
    "A7. [수행 일정",
)


def make_run(template_rPr, text, color=None, bold=None):
    r = etree.Element(f"{W}r")
    rPr = copy.deepcopy(template_rPr) if template_rPr is not None else etree.Element(f"{W}rPr")
    if color is not None:
        c = rPr.find(f"{W}color")
        if c is None:
            c = etree.SubElement(rPr, f"{W}color")
        c.set(f"{W}val", color)
    if bold is True:
        if rPr.find(f"{W}b") is None:
            etree.SubElement(rPr, f"{W}b")
    elif bold is False:
        for tag in (f"{W}b", f"{W}bCs"):
            el = rPr.find(tag)
            if el is not None:
                rPr.remove(el)
    r.append(rPr)
    t = etree.SubElement(r, f"{W}t")
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return r


def transform_ending(text):
    s = text.rstrip()
    if not s or s.endswith("."):
        return text
    for pat, repl in ENDING_RULES:
        new_s, n = re.subn(pat, repl, s)
        if n > 0:
            return new_s
    return text


def unify_a_header(p):
    """A1.~A8. 헤더: 'A1.' 파랑(#2563EB, Bold) + ' 제목' 검정(#1E293B, Bold), 종결 '~함.' 통일."""
    full_txt = "".join(p.itertext()).strip()
    m = re.match(r"^(A\d+\.)\s*(.*)$", full_txt)
    if not m:
        return False
    label, title = m.group(1), m.group(2)

    if not full_txt.startswith("A7. [수행 일정"):
        title = transform_ending(title)

    runs = p.findall(f"{W}r")
    tpl_rPr = runs[0].find(f"{W}rPr") if runs else None
    for child in list(p):
        if child.tag != f"{W}pPr":
            p.remove(child)

    p.append(make_run(tpl_rPr, f"{label} ", color="2563EB", bold=True))
    p.append(make_run(tpl_rPr, title, color="1E293B", bold=True))
    return True


def unify_body_ending(p):
    """본문/요약 단락의 마지막 텍스트 run 끝을 '~함.'으로 안전하게 통일 (OMML 수식 보존)."""
    full_txt = "".join(p.itertext()).strip()
    if not full_txt:
        return False
    if re.match(r"^(\d+\.|■|▸|\[섹션|\[검토|A\d+\.)", full_txt):
        return False
    for sp in SKIP_PREFIXES:
        if full_txt.startswith(sp):
            return False
    if full_txt.endswith("."):
        return False

    # Find last <w:r> that has non-empty <w:t>
    w_runs = [r for r in p.findall(f"{W}r") if "".join(t.text or "" for t in r.findall(f"{W}t")).strip()]
    if not w_runs:
        return False
    last_r = w_runs[-1]
    t_els = [t for t in last_r.findall(f"{W}t") if t.text and t.text.strip()]
    if not t_els:
        return False
    last_t = t_els[-1]
    old_t = last_t.text
    new_t = transform_ending(old_t)
    if new_t != old_t:
        last_t.text = new_t
        return True
    return False


def main():
    shutil.copy2(DOCX_PATH, BACKUP_PATH)
    with zipfile.ZipFile(DOCX_PATH, "r") as zin:
        xml_bytes = zin.read("word/document.xml")
        other_files = {
            item.filename: zin.read(item.filename)
            for item in zin.infolist()
            if item.filename != "word/document.xml"
        }

    root = etree.fromstring(xml_bytes)
    body = root.find(f"{W}body")

    a_count = 0
    b_count = 0
    for p in body.findall(f"{W}p"):
        txt = "".join(p.itertext()).strip()
        if re.match(r"^A\d+\.", txt):
            if unify_a_header(p):
                a_count += 1
        else:
            if unify_body_ending(p):
                b_count += 1

    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DOCX_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print(f"SUCCESS: unified A-headers={a_count}, unified body endings={b_count}, oMath={len(root.findall(f'.//{M}oMath'))}")


if __name__ == "__main__":
    main()
