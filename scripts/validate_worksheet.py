#!/usr/bin/env python3
import argparse
import re
import zipfile
from pathlib import Path

from docx import Document


def main():
    p = argparse.ArgumentParser(description="생성한 수학 시험지 구조 검사")
    p.add_argument("docx")
    p.add_argument("--expected-count", type=int, required=True)
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--unit", required=True)
    p.add_argument("--difficulty", choices=("쉬움", "보통", "어려움"))
    p.add_argument("--min-images", type=int, default=0)
    a = p.parse_args()
    path = Path(a.docx)
    if not path.exists() or path.stat().st_size < 5000:
        raise SystemExit("FAIL: DOCX가 없거나 지나치게 작습니다.")
    doc = Document(path)
    image_uses = len(doc.inline_shapes)
    text = "\n".join(x.text for x in doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text += "\n" + cell.text
    for section in doc.sections:
        for header in (section.header, section.first_page_header):
            for table in header.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += "\n" + cell.text
    if f"{a.grade}학년" not in text or a.unit not in text:
        raise SystemExit("FAIL: 학년 또는 단원 표기가 없습니다.")
    if a.difficulty and f"난이도: {a.difficulty}" not in text and f"· {a.difficulty}" not in text:
        raise SystemExit(f"FAIL: 난이도 표기가 없습니다: {a.difficulty}")
    answers = len(re.findall(r"정답:\s*", text))
    if answers != a.expected_count:
        raise SystemExit(f"FAIL: 정답 수 {answers}, 기대값 {a.expected_count}")
    if "정답지" not in text:
        raise SystemExit("FAIL: 정답지가 없습니다.")
    if re.search(r"\(\s+\)", text):
        raise SystemExit("FAIL: 문제지에 공백뿐인 괄호형 답란이 남아 있습니다.")
    with zipfile.ZipFile(path) as z:
        bad = [n for n in z.namelist() if "placeholder" in n.lower()]
        if bad:
            raise SystemExit("FAIL: placeholder 파일이 남아 있습니다.")
        images = [n for n in z.namelist() if n.startswith("word/media/")]
        if image_uses < a.min_images:
            raise SystemExit(f"FAIL: 이미지 사용 수 {image_uses}, 최소 기대값 {a.min_images}")
    difficulty = f", 난이도 {a.difficulty}" if a.difficulty else ""
    print(f"PASS: {a.grade}학년 {a.unit}, {a.expected_count}문제{difficulty}, 이미지 사용 {image_uses}개")


if __name__ == "__main__":
    main()
