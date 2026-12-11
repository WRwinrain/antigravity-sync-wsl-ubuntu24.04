import zipfile, re
import xml.etree.ElementTree as ET

PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17.docx'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'

# Read existing v17
zin = zipfile.ZipFile(PATH, 'r')
members = {item.filename: zin.read(item.filename) for item in zin.infolist()}
infolist = zin.infolist()
zin.close()

raw = members['word/document.xml']
for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', raw.decode('utf-8')[:1500]):
    ET.register_namespace(prefix, uri)

root = ET.fromstring(raw)
body = root.find(W + 'body')

def ptext(el):
    return ''.join(t.text or '' for t in el.iter(W + 't'))

# 1. Remove body[146..149]: pass-rate bullet, spacer, table, spacer
children = list(body)
target_idx = None
for i, el in enumerate(children):
    if el.tag == W + 'p' and ptext(el).startswith('• 절대거리 오차율 5% 이내 달성률('):
        target_idx = i
        break
assert target_idx is not None, 'Pass-rate bullet not found!'
assert children[target_idx + 1].tag == W + 'p' and ptext(children[target_idx + 1]).strip() == ''
assert children[target_idx + 2].tag == W + 'tbl' and '14.46%' in ptext(children[target_idx + 2])
assert children[target_idx + 3].tag == W + 'p' and ptext(children[target_idx + 3]).strip() == ''

for k in range(4):
    body.remove(children[target_idx + k])
print('Removed pass-rate bullet, table, and surrounding spacers (4 body elements).')

# 2. Replace text cleanly inside single runs (preserve exact run formatting!)
EDITS = [
    (
        '1.5~3.0m 근거리 구간에서 대표 모델 중 가장 낮은 평균 오차율은 25.88%(2.0m 단일 거리 기준 16.09%)였으며, 5% 이내 달성률도 전체 구간에서 최대 14.46%에 그쳐 일반 산업 환경에서는 HW(ToF) 보정 결합이 필수적임.',
        '1.5~3.0m 근거리 구간에서 대표 모델 중 가장 낮은 평균 오차율은 25.88%(2.0m 단일 거리 기준 16.09%)였고, 초근접(0.3~1.0m) 구간에서는 64.32% 이상으로 나타나 일반 산업 환경에서는 HW(ToF) 보정 결합이 필수적임.'
    ),
    (
        '1차 테스트에서 1.5~3.0m 구간의 최저 평균 절대거리 오차율은 25.88%(2.0m 단일 거리 기준 16.09%)였으며, 5% 이내 달성률은 최고 달성 모델 기준으로 근거리 구간 20.61%, 전체 구간 14.46%에 그쳤음. 초근접(0.3~1.0m) 구간에서는 오차율이 64.32% 이상으로 급증함.',
        '1차 테스트에서 1.5~3.0m 구간의 최저 평균 절대거리 오차율은 25.88%(2.0m 단일 거리 기준 16.09%)였으며, 전 구간(0.3~3.0m) 최저 평균 오차율도 41.32%로 목표(5% 이내)와 큰 격차를 보였음. 특히 초근접(0.3~1.0m) 구간에서는 오차율이 64.32% 이상으로 급증함.'
    ),
    (
        '초근접(0.3~1.0m) 구간에서는 64.32% 이상으로 나타남. 5% 이내 달성률은 최고 달성 모델 기준 전체 구간 14.46%(근거리 구간 20.61%)에 그쳤으며, SW 단독 깊이 오차율은 2차 테스트에서 기준선으로 함께 산출할 예정임.',
        '초근접(0.3~1.0m) 구간에서는 64.32% 이상으로 나타남. SW 단독 깊이 오차율은 2차 테스트에서 기준선으로 함께 산출할 예정임.'
    ),
]

for old, new in EDITS:
    found = 0
    for t in root.iter(W + 't'):
        if t.text and old in t.text:
            t.text = t.text.replace(old, new)
            t.set(XML_SPACE, 'preserve')
            found += 1
    assert found == 1, f'Expected 1 single-run match, got {found} for: {old[:50]}'
    print('Updated single run:', old[:55])

xml_bytes = (
    "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n"
    + ET.tostring(root, encoding='unicode')
).encode('utf-8')
assert b'ns0:' not in xml_bytes, 'Unexpected ns0 prefix!'

with zipfile.ZipFile(PATH, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in infolist:
        buf = xml_bytes if item.filename == 'word/document.xml' else members[item.filename]
        zout.writestr(item, buf)

print('WROTE', PATH)
