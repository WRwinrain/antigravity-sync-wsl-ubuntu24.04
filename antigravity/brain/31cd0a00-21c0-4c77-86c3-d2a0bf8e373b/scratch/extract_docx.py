import zipfile
import xml.etree.ElementTree as ET
import os
import sys

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
}

def extract_text_from_elem(elem):
    parts = []
    for child in elem.iter():
        tag = child.tag
        if tag == f"{{{NS['w']}}}t" or tag == f"{{{NS['m']}}}t":
            if child.text:
                parts.append(child.text)
        elif tag == f"{{{NS['w']}}}tab":
            parts.append('\t')
        elif tag == f"{{{NS['w']}}}br":
            br_type = child.attrib.get(f"{{{NS['w']}}}type", '')
            if br_type == 'page':
                parts.append('[PAGE_BREAK]')
            else:
                parts.append('\n')
        elif tag == f"{{{NS['w']}}}pageBreakBefore":
            parts.append('[PAGE_BREAK_BEFORE]')
    return ''.join(parts)

def inspect_docx(path, out_txt_path):
    with zipfile.ZipFile(path, 'r') as z:
        xml_content = z.read('word/document.xml')
        # Also check app.xml for saved page count / word count metadata
        app_info = {}
        if 'docProps/app.xml' in z.namelist():
            app_root = ET.fromstring(z.read('docProps/app.xml'))
            for ch in app_root:
                tag = ch.tag.split('}')[-1]
                app_info[tag] = ch.text

    root = ET.fromstring(xml_content)
    body = root.find('w:body', NS)

    lines = []
    stats = {
        'total_words': 0,
        'total_chars': 0,
        'paragraphs': 0,
        'tables': 0,
        'images': 0,
        'equations_omathpara': 0,
        'equations_omath': 0,
        'sections': [],
    }

    current_section = {'title': 'FRONT_MATTER', 'words': 0, 'chars': 0, 'paras': 0, 'tables': 0, 'table_rows': 0, 'images': 0, 'img_height_cm': 0.0, 'eq_para': 0}
    stats['sections'].append(current_section)

    for idx, elem in enumerate(body):
        tag = elem.tag.split('}')[-1]
        if tag == 'p':
            pPr = elem.find('w:pPr', NS)
            style = ''
            if pPr is not None:
                pStyle = pPr.find('w:pStyle', NS)
                if pStyle is not None:
                    style = pStyle.attrib.get(f"{{{NS['w']}}}val", '')
            text = extract_text_from_elem(elem).strip()

            # Check images
            extents = elem.findall('.//wp:extent', NS)
            img_info = []
            for ext in extents:
                cx = int(ext.attrib.get('cx', 0)) / 360000.0 # cm
                cy = int(ext.attrib.get('cy', 0)) / 360000.0 # cm
                img_info.append(f"{cx:.2f}x{cy:.2f}cm")
                stats['images'] += 1
                current_section['images'] += 1
                current_section['img_height_cm'] += cy

            # Check display equations
            omath_paras = elem.findall('.//m:oMathPara', NS)
            omaths = elem.findall('.//m:oMath', NS)
            if omath_paras:
                stats['equations_omathpara'] += len(omath_paras)
                current_section['eq_para'] += len(omath_paras)
            if omaths:
                stats['equations_omath'] += len(omaths)

            # Detect headings
            is_heading = False
            if style.lower().startswith('heading') or 'heading' in style.lower() or 'title' in style.lower() or 'mdpi_2' in style.lower() or 'mdpi_1' in style.lower():
                if text and ('heading' in style.lower() or 'mdpi_2' in style.lower()):
                    is_heading = True
            # Also detect numbered headings if style isn't explicit
            if not is_heading and text:
                import re
                if re.match(r'^(\d+\.(\d+\.)*\s+[A-Z가-힣]|References|Abstract|Appendix|Supplementary|Author Contributions|Funding|Institutional|Informed|Data Availability|Acknowledgments|Conflicts of Interest|Abbreviations)', text) and len(text) < 120:
                    if style in ('', 'Normal', 'MDPI_2.1_heading1', 'MDPI_2.2_heading2', 'MDPI_2.3_heading3', 'MDPI_3.1_text', 'MDPI_5.1_figure_caption') or 'heading' in style.lower():
                        if not text.startswith('Figure ') and not text.startswith('Table '):
                            is_heading = True

            if is_heading and text:
                current_section = {'title': f"[{style}] {text}", 'words': 0, 'chars': 0, 'paras': 0, 'tables': 0, 'table_rows': 0, 'images': 0, 'img_height_cm': 0.0, 'eq_para': 0}
                stats['sections'].append(current_section)

            words = len(text.split())
            stats['total_words'] += words
            stats['total_chars'] += len(text)
            stats['paragraphs'] += 1
            current_section['words'] += words
            current_section['chars'] += len(text)
            current_section['paras'] += 1

            prefix = f"[P style={style}]"
            if img_info:
                prefix += f"[IMG: {', '.join(img_info)}]"
            if omath_paras:
                prefix += f"[EQ_DISPLAY:{len(omath_paras)}]"
            if text or img_info or omath_paras:
                lines.append(f"{prefix} {text}")

        elif tag == 'tbl':
            stats['tables'] += 1
            current_section['tables'] += 1
            rows = elem.findall('w:tr', NS)
            current_section['table_rows'] += len(rows)
            lines.append(f"\n[TABLE rows={len(rows)}]")
            for r_i, row in enumerate(rows):
                cells = row.findall('w:tc', NS)
                cell_texts = []
                for c in cells:
                    ct = ' '.join(extract_text_from_elem(p).strip() for p in c.findall('.//w:p', NS)).strip()
                    cell_texts.append(ct)
                    w_cnt = len(ct.split())
                    stats['total_words'] += w_cnt
                    stats['total_chars'] += len(ct)
                    current_section['words'] += w_cnt
                    current_section['chars'] += len(ct)
                lines.append(f"  Row {r_i}: | " + " | ".join(cell_texts) + " |")
            lines.append("[/TABLE]\n")

    with open(out_txt_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    print(f"=== {os.path.basename(path)} ===")
    print("app.xml:", app_info)
    print(f"Total words: {stats['total_words']}, chars: {stats['total_chars']}, paras: {stats['paragraphs']}, tables: {stats['tables']}, images: {stats['images']}, eq_display: {stats['equations_omathpara']}, eq_all: {stats['equations_omath']}")
    print("\n--- Section Breakdown ---")
    for s in stats['sections']:
        print(f"  {s['title'][:80]:80s} | words={s['words']:5d} | paras={s['paras']:3d} | tbl={s['tables']}({s['table_rows']}r) | img={s['images']}({s['img_height_cm']:.1f}cm) | eq={s['eq_para']}")

if __name__ == '__main__':
    inspect_docx(sys.argv[1], sys.argv[2])
