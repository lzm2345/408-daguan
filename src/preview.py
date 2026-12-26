"""只预览一道题的题面和解答，省去整书组版。"""

import re
import sys
from pathlib import Path

import pymupdf as f

from extract import build
from pdfdraw import label, make_region
from recall import extract_pdf
from typeset import compile_file, format_d, read_notes, solutions


def preview(key):
    if not re.fullmatch(r"20\d\d-\d\d", key):
        raise SystemExit("请输入四位招生年份和两位题号，例如 2011-01")
    year, n = map(int, key.split("-"))
    if not 2009 <= year <= 2027 or not 1 <= n <= 47:
        raise SystemExit("可选招生年份为 2009—2027，题号为 01—47。")
    notes = read_notes()
    if year == 2027:
        bank, questions = extract_pdf(save=False)
        item = bank[n - 1]
        if n >= 41:
            item["a"] = solutions()[n - 41]
        index = n - 1
    else:
        item = build(save=False)[(year - 2009) * 47 + n - 1]
        compile_file("preview-q", [format_d(item, "q", notes)])
        questions, index = f.open("tmp/preview-q.pdf"), 0
    assert item["id"] == key
    compile_file("preview-a", [format_d(item, "a", notes)])
    answers = f.open("tmp/preview-a.pdf")
    pieces = [
        (doc, i, f.Rect(make_region(doc, i)))
        for doc, i in ((questions, index), (answers, 0))
    ]
    result = f.open()
    page = result.new_page(
        width=528, height=72 + sum(r.height * 480 / r.width for _, _, r in pieces)
    )
    page.insert_text(
        (24, 24), label(item), fontname="china-s", fontsize=11, color=(0, 0.2, 0.6)
    )
    y = 36
    for doc, i, r in pieces:
        bottom = y + r.height * 480 / r.width
        page.show_pdf_page(f.Rect(24, y, 504, bottom), doc, i, clip=r)
        y = bottom + 14
    target = Path("tmp", key + ".pdf")
    result.save(target, garbage=4, deflate=True)
    print("单题预览已生成", target)


if __name__ == "__main__":
    preview(sys.argv[1])
