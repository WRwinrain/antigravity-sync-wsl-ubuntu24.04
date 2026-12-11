"""Build 순천향대학교 연구 개발에 대한 문의사항 답변서_v13.docx cleanly."""

import sys
SCRATCH = "/home/winrain/.gemini/antigravity/brain/9e6a14aa-dadb-4df7-bf4f-8f34a296ab72/scratch"
sys.path.insert(0, SCRATCH)

from docx_builder import DocxBuilder
from v13_part1 import build_part1
from v13_part2 import build_part2

TEMPLATE = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v12-1.docx"
OUTPUT = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v13.docx"


def main():
    doc = DocxBuilder(TEMPLATE)
    build_part1(doc)
    build_part2(doc)
    doc.save(OUTPUT)


if __name__ == "__main__":
    main()
