"""构建成册后，在仓库根目录运行 python tools/update_docs.py。"""

import csv
from itertools import groupby
from pathlib import Path

import pymupdf


def span(items, start, end=None):
    a = min(int(q[start]) for q in items)
    b = max(int(q[end or start]) for q in items)
    return str(a) if a == b else f"{a}–{b}"


def main():
    with Path("output/408大观·逐题索引.csv").open(
        encoding="utf-8-sig", newline=""
    ) as fp:
        rows = sorted(csv.DictReader(fp), key=lambda r: int(r["逐题版PDF页"]))
    sample = next(r for r in rows if r["招生年份"] == "2026" and r["原题号"] == "45")
    lines = [
        "# 46 个专题的页码",
        "",
        "以下是 PDF 阅读器显示的页码，包含封面和目录。大图和逐题版的练习册与解答册页码一一对应。A4 版相邻专题有时共用一页。",
        "",
        f"例如，2026 年第 45 题属于「{sample['专题名称']}」。查逐题索引可以定位到大图第 {sample['大图版PDF页']} 页、逐题版第 {sample['逐题版PDF页']} 页、纸笔版第 {sample['A4纸笔起始页']} 页、紧凑版第 {sample['A4紧凑起始页']} 页。",
        "",
        "想按年找单题，可以在大图版第 48 页点年份与题号的交叉格。",
        "",
    ]
    for subject, qs in groupby(rows, key=lambda r: r["科目"]):
        lines += [
            f"## {subject}",
            "",
            "| 专题 | 题数 | 大图 | 逐题 | A4 纸笔 | A4 紧凑 |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for index, group in groupby(qs, key=lambda r: r["专题编号"]):
            items = list(group)
            cells = [
                f"{int(index):02} {items[0]['专题名称']}",
                str(len(items)),
                span(items, "大图版PDF页"),
                span(items, "逐题版PDF页"),
                span(items, "A4纸笔起始页", "A4纸笔结束页"),
                span(items, "A4紧凑起始页", "A4紧凑结束页"),
            ]
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    Path("docs/topics.md").write_text("\n".join(lines), "utf8", newline="\n")
    with pymupdf.open("output/pdf/408大观·无答案版.pdf") as pdf:
        pdf[0].get_pixmap().save("docs/contents.png")


if __name__ == "__main__":
    main()
