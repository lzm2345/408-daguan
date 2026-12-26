"""出版 408 大观。先生成原始向量页，再加目录、跳转与分专题包。"""

import csv
import io
import json
import math
import sys
import time
import zipfile
from pathlib import Path

import pymupdf as f
from reportlab.pdfgen.canvas import Canvas

from boards import T, subjects
from pdfdraw import BG, BLUE, PARENT, RED, WHITE, Art, H, Panel, W, label, variant

OUT = Path("output")
PUB = OUT / "pdf"
PUB.mkdir(parents=True, exist_ok=True)
SUP = OUT / "逐题阅读"
SUP.mkdir(exist_ok=True)
VHEAD = "#053C9D"
INK = "#132338"
TXT = "#3C5055"
SOFT = "#577068"
TINT = "#E6EEE8"
LIGHT = "#F6F8F6"
FR = "#B9C8BE"


def writemeta(path, m):
    path.write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")), "utf8")


def readmeta(path):
    return json.loads(path.read_text("utf8"))


def number(n):
    return f"{n:.5f}".rstrip("0").rstrip(".") or "0"


def xybox(b, h=H):
    x, y, x2, y2 = b
    return " ".join(map(number, (x, h - y2, x2, h - y)))


def goto(xrefs, num, box=None, h=H):
    op = "/Fit" if box is None else "/FitR " + xybox(box, h)
    return f"[{xrefs[num]} 0 R {op}]"


def wrap(b, s):
    x, y, x1, y1 = b
    return [x - s, y - s, x1 + s, y1 + s]


def links(doc, xrefs, i, boxes):
    h = doc[i].rect.height
    sizes = {i: h}
    # Raw destination rectangles avoid DPI-specific zoom settings.
    refs = []
    for source, n, target in boxes:
        if n not in sizes:
            sizes[n] = doc[n].rect.height
        xr = doc.get_new_xref()
        obj = f"<</Type /Annot /Subtype /Link /H /N /Border [0 0 0] /Rect [{xybox(source, h)}] /Dest {goto(xrefs, n, target, sizes[n])}>>"
        doc.update_object(xr, obj)
        refs.append(f"{xr} 0 R")
    doc.xref_set_key(xrefs[i], "Annots", "[" + " ".join(refs) + "]")


def setup(doc, title, detail, toc, first=0):
    doc.set_metadata(
        {
            "title": title,
            "author": "408 大观 · 个人学习整理",
            "subject": detail,
            "keywords": "408 计算机学科专业基础 数据结构 计算机组成原理 操作系统 计算机网络 2009-2027",
            "creator": "408 大观 · Typst / PyMuPDF",
        }
    )
    xrefs = [doc.page_xref(i) for i in range(len(doc))]
    doc.set_toc([[lev, t, n + 1] for lev, t, n, r in toc], collapse=1)
    heights = [page.rect.height for page in doc]
    for xr, (_, t, n, r) in zip(doc.get_outline_xrefs(), toc):
        dest = goto(xrefs, n, r, heights[n])
        doc.xref_set_key(xr, "A", f"<</S /GoTo /D {dest}>>")
    root = doc.pdf_catalog()
    doc.xref_set_key(root, "Lang", "(zh-CN)")
    doc.xref_set_key(root, "OpenAction", goto(xrefs, first, None))
    doc.xref_set_key(root, "PageLayout", "/SinglePage")
    doc.xref_set_key(root, "PageMode", "/UseNone")
    doc.xref_set_key(root, "ViewerPreferences", "<</DisplayDocTitle true>>")


def btn(p, x, y, w, h, caption):
    p.box(x, y, w, h, WHITE, VHEAD, 1.1, 8)
    p.txt(x + w * 0.5, y + h / 2, caption, 18, VHEAD, "PingB", "mid", w - 25)
    return [x, y, x + w, y + h]


def intro(c, art):
    p = Panel(c, H)
    p.box(0, 0, W, H, BG)
    # Compact directory in the same frame and title-strip language as the reference boards.
    p.txt(46, 79, "408 大观", 51, INK, "PingB")
    p.txt(302, 65, "全国硕士研究生招生考试", 19, TXT, "Ping")
    p.txt(302, 98, "计算机学科专业基础", 23, INK, "PingB")
    p.txt(1319, 69, variant(art.ans), 26, VHEAD, "PingB", "right")
    p.txt(1319, 103, "2009—2026 年真题　＋　2027 年回忆版", 16.4, TXT, "Ping", "right")
    p.box(46, 138, 1274, 1, FR)
    p.txt(46, 181, "专题目录", 25, INK, "PingB")
    p.txt(178, 183, "46 个专题　/　234 个考点分组　/　893 道题", 17, TXT)
    switch = btn(p, 1090, 158, 230, 45, "按年份、题号查找　→")
    hits = [(switch, len(art.boards) + 1, None)]
    for i, s in enumerate(subjects):
        items = [r for r in art.boards if r["subject"] == s]
        x = 45 + 323 * i
        y = 226
        w = 306
        total = sum(t["n"] for t in items)
        rh = 41
        ht = 62 + len(items) * rh + 12
        p.box(x, y, w, ht, PARENT, FR, 0.95, 10)
        p.box(x, y, w, 52, BLUE, rad=9)
        p.box(x, y + 30, w, 22, BLUE)
        p.txt(x + 16, y + 26, s, 21, WHITE, "PingB")
        p.txt(x + w - 14, y + 26, f"{total} 题", 15, WHITE, "Ping", "right")
        hits.append(([x, y, x + w, y + 52], items[0]["idx"], None))
        for j, b in enumerate(items):
            yl = y + 61 + rh * j
            p.box(x + 9, yl, w - 18, rh - 3, WHITE, rad=3)
            p.txt(x + 19, yl + 19, f"{b['idx']:02}", 16, VHEAD, "PingB")
            p.txt(x + 50, yl + 19, b["name"], 16.0, INK, "Ping", mw=w - 100)
            p.txt(x + w - 20, yl + 19, str(b["n"]), 14.6, SOFT, "Helv", "right")
            hits.append(([x + 9, yl, x + w - 9, yl + rh - 3], b["idx"], None))
        if i == 3:
            y2 = y + ht + 14
            p.box(x, y2, w, 186, WHITE, FR, 0.9, 9)
            p.txt(x + 17, y2 + 27, "题签颜色", 17, INK, "PingB")
            for j, (cl, label1, label2) in enumerate(
                (
                    (BLUE, "2009—2026", "18 套　846 题"),
                    (RED, "2027 回忆版", "1 套　47 题"),
                )
            ):
                cy = y2 + 65 + 38 * j
                p.box(x + 17, cy - 10, 24, 20, cl, rad=4)
                p.txt(x + 52, cy, label1, 15.5, INK)
                p.txt(x + w - 16, cy, label2, 14.5, TXT, how="right")
            p.txt(
                x + 17,
                y2 + 151,
                "回忆版题干、题号和答案可能有调整。",
                14.3,
                TXT,
                mw=w - 31,
            )
    p.box(46, 897, 1274, 1, FR)
    p.txt(46, 931, "阅读方法", 17, INK, "PingB")
    p.txt(
        160,
        931,
        "专题大图随内容扩页。点浅绿分组标题或彩色题签可放大，点题签右侧的分值回到整图。",
        16.2,
        TXT,
    )
    p.txt(46, 970, "快速返回", 17, INK, "PingB")
    p.txt(
        160,
        970,
        "整图左上角返回这里，右上角打开年份索引。若阅读器未响应放大，请用书签定位，或打开配套的逐题版。",
        16.2,
        TXT,
    )
    c.showPage()
    return hits


def yearpage(c, art, metadata):
    p = Panel(c, H)
    p.box(0, 0, W, H, BG)
    p.txt(43, 70, "年份与题号索引", 38, INK, "PingB")
    p.txt(360, 76, "408 大观　/　" + variant(art.ans), 18, SOFT)
    link = btn(p, 1110, 49, 211, 46, "←　返回专题目录")
    p.txt(
        45,
        131,
        "先找年份，再找原卷题号。格内数字是专题编号，点击数字可直接跳到对应题卡。",
        18,
        TXT,
    )
    hits = [(link, 0, None)]
    lookup = {
        card["id"]: (bp["idx"], wrap(card["box"], bp["scale"] * 7))
        for bp in metadata
        for card in bp["cards"]
    }
    x = 44
    sy = 182
    left = 77
    rw = 25.55
    rh = 33.0
    p.box(x - 4, sy - 5, left + 47 * rw + 8, 710 + 30, PARENT, FR, 0.8, 8)
    p.txt(x + left / 2, sy + 36, "年份", 16, INK, "PingB", "mid")
    p.box(x + left, sy + 3, rw * 40 - 1, 34, BLUE, rad=4)
    p.box(x + left + 40 * rw, sy + 3, rw * 7 - 1, 34, "#265A57", rad=4)
    p.txt(x + left + 20 * rw, sy + 20, "单项选择题　01—40", 16, WHITE, "PingB", "mid")
    p.txt(
        x + left + 43.5 * rw, sy + 20, "综合应用题　41—47", 14.1, WHITE, "PingB", "mid"
    )
    for j in range(47):
        p.txt(x + left + (j + 0.5) * rw, sy + 55, str(j + 1), 14, INK, "PingB", "mid")
    for i, year in enumerate(range(2009, 2028)):
        yl = sy + 72 + i * rh
        p.box(x + 1, yl, left - 3, rh - 1, WHITE if year != 2027 else "#FFF0EC")
        p.txt(
            x + left / 2,
            yl + (rh - 1) / 2,
            str(year),
            16,
            INK if year != 2027 else "#D61514",
            "PingB",
            "mid",
        )
        for j in range(47):
            xl = x + left + j * rw
            color = (
                ("#FFFFFF" if i % 2 == 0 else "#F7F9F9")
                if j < 40
                else ("#E0EFE9" if i % 2 == 0 else "#E8F5EF")
            )
            if year == 2027:
                color = "#FFF5F2"
            idx, rect = lookup[f"{year}-{j + 1:02}"]
            p.box(xl, yl, rw - (2 if (j + 1) % 5 == 0 else 0.8), rh - 1, color)
            p.txt(
                xl + rw / 2 - 0.45,
                yl + rh / 2 - 0.5,
                f"{idx:02}",
                13.8,
                (BLUE if j < 40 else "#185E56") if year != 2027 else "#C5261D",
                "Helv",
                "mid",
            )
            hits.append(([xl, yl, xl + rw, yl + rh], idx, rect))
    p.txt(
        45,
        944,
        "2009—2026 年每卷 40 道选择题、7 道综合应用题。每卷满分 150 分，试题按招生年份标注。",
        16,
        TXT,
    )
    p.txt(
        45,
        980,
        "2027 年为考后回忆版。本册第 26 题为写时复制，第 27 题为实时调度。不同回忆稿请按题干核对。",
        16,
        "#94413B",
    )
    c.showPage()
    return hits


def destination_outline(m, pos, levels, qs, part=True):
    toc = []
    sub = ""
    look = {v["id"]: v for v in qs}
    for b in m:
        i = pos[b["idx"]]
        s = b["subject"]
        a = b["scale"]
        if part and s != sub:
            toc.append((1, s, i, None))
            sub = s
        toc.append((levels, f"{b['idx']:02}　{b['name']}（{b['count']} 题）", i, None))
        for group in b["groups"]:
            toc.append((levels + 1, group["name"], i, wrap(group["box"], 7 * a)))
            for card in b["cards"]:
                if card["g"] == group["name"]:
                    q = look[card["id"]]
                    toc.append((levels + 2, label(q), i, wrap(card["box"], 6 * a)))
    return toc


def boardlinks(b, i, year=None):
    a = b["scale"]
    boxes = []
    x, y, x1, y1 = b["title"]
    if year is not None:
        boxes.extend(
            [
                ([x, y, x1 - 250 * a, y1], 0, None),
                ([x1 - 250 * a, y, x1, y1], year, None),
            ]
        )
    else:
        boxes.append(([x, y, x1, y1], i, None))
    for g in b["groups"]:
        x, y, x1, y1 = g["title"]
        boxes.extend(
            [
                ([x, y, x1 - 40 * a, y1], i, wrap(g["box"], 7 * a)),
                ([x1 - 40 * a, y, x1, y1], i, None),
            ]
        )
    for card in b["cards"]:
        x, y, x1, y1 = card["title"]
        boxes.extend(
            [
                ([x, y, x1 - 100 * a, y1], i, wrap(card["box"], 6 * a)),
                ([x1 - 100 * a, y, x1, y1], i, None),
            ]
        )
    return boxes


def pdf_opts():
    return dict(garbage=3, deflate=True, use_objstms=1, compression_effort=5)


def emit(art, doc, metadata):
    suffix = "a" if art.ans else "q"
    b = io.BytesIO()
    c = Canvas(b, pagesize=(W, H), pageCompression=1, invariant=1)
    front = intro(c, art)
    year = yearpage(c, art, metadata)
    c.save()
    pages = f.open(stream=b.getvalue(), filetype="pdf")
    doc.insert_pdf(pages, from_page=0, to_page=0, start_at=0, final=0)
    doc.insert_pdf(pages, from_page=1, to_page=1)
    end = len(doc) - 1
    xref = [doc.page_xref(i) for i in range(len(doc))]
    links(doc, xref, 0, front)
    links(doc, xref, end, year)
    for i, m in enumerate(metadata, 1):
        links(doc, xref, i, boardlinks(m, i, end))
    toc = [(1, "专题目录", 0, None), (1, "年份与题号索引", end, None)]
    toc += destination_outline(
        metadata, {x["idx"]: x["idx"] for x in metadata}, 2, art.flat
    )
    title = "408大观·" + variant(art.ans)
    setup(
        doc, title, "2009—2026 年真题及 2027 年回忆版 · 46 个专题 · 自适应大画布", toc
    )
    dest = PUB / (title + ".pdf")
    doc.save(dest, **pdf_opts())
    writemeta(T / ("boards-" + suffix + ".json"), metadata)
    print(dest, len(doc), len(toc), "marks", dest.stat().st_size, flush=True)


def book(art):
    # The linear algebra sample uses a 600 pt, variable-height card with a black year heading.
    b = io.BytesIO()
    c = Canvas(b, pagesize=(600, 300), pageCompression=1, invariant=1)
    toc = []
    sub = ""
    entries = []
    scale = 520 / 480
    for br in art.boards:
        if sub != br["subject"]:
            sub = br["subject"]
            toc.append((1, sub, len(entries), None))
        toc.append((2, f"{br['idx']:02}　{br['name']}", len(entries), None))
        for group, questions in br["groups"].items():
            toc.append((3, group, len(entries), None))
            for q in questions:
                ident = q["id"]
                h = math.ceil(
                    (art.base_content[ident] + (24 if art.ans else 0)) * scale
                    + (134 if art.ans else (165 if q["n"] <= 40 else 234))
                )
                idx = len(entries)
                toc.append((4, label(q), idx, None))
                c.setPageSize((600, h))
                p = Panel(c, h)
                p.txt(
                    39,
                    32,
                    label(q),
                    18.7,
                    RED if q["year"] == 2027 else "#11171C",
                    mw=291,
                )
                p.txt(
                    561, 33, f"{br['idx']:02}　{group}", 12.2, SOFT, how="right", mw=220
                )
                p.box(40, 55, 520, 0.65, "#D0DCD7")
                p.txt(
                    40,
                    h - 24,
                    "408 大观　/　" + variant(art.ans) + "　/　" + br["subject"],
                    10.7,
                    "#66726D",
                )
                p.txt(
                    560,
                    h - 24,
                    f"{q['points']} 分　　{idx + 1} / 893",
                    10.7,
                    "#66726D",
                    how="right",
                )
                c.showPage()
                entries.append(
                    dict(id=ident, page=idx + 1, idx=br["idx"], group=group, h=h)
                )
    c.save()
    book = f.open(stream=b.getvalue(), filetype="pdf")
    assert len(entries) == len(art.flat)
    for i, (q, z) in enumerate(zip(art.flat, entries)):
        assert q["id"] == z["id"]
        z["regions"] = art.draw(book[i], q, 40.0, 75.0, scale, 24.0)
    title = "408大观·逐题阅读·" + variant(art.ans)
    setup(book, title, "2009—2026 年真题及 2027 年回忆版 · 一题一页", toc)
    suffix = "a" if art.ans else "q"
    writemeta(T / ("single-" + suffix + ".json"), entries)
    file = SUP / (title + ".pdf")
    book.save(file, **pdf_opts())
    book.close()
    print(file, len(entries), len(toc), "marks", file.stat().st_size, flush=True)


def split(art, doc, metadata, z):
    for i, b in enumerate(metadata):
        dest = f.open()
        dest.insert_pdf(doc, from_page=i, to_page=i, links=False, annots=False)
        toc = destination_outline([b], {b["idx"]: 0}, 1, art.flat, False)
        links(dest, [dest.page_xref(0)], 0, boardlinks(b, 0))
        title = f"{b['idx']:02} {b['name']}·{variant(art.ans)}"
        setup(dest, title, "408 大观 · " + b["subject"], toc)
        path = (
            "408大观分专题/"
            + b["subject"]
            + "/"
            + variant(art.ans)
            + "/"
            + title
            + ".pdf"
        )
        z.writestr(path, dest.tobytes(**pdf_opts()))
        dest.close()


def csvfile(art):
    heads = [
        "招生年份",
        "原题号",
        "分值",
        "卷别",
        "科目",
        "专题编号",
        "专题名称",
        "考点分组",
        "大图版PDF页",
        "逐题版PDF页",
        "共用题面来源",
        "历史考点",
        "交叉考点",
    ]
    rows = []
    for board in art.boards:
        for gp, items in board["groups"].items():
            for q in items:
                idx = board["idx"]
                rows.append(
                    [
                        q["year"],
                        q["n"],
                        q["points"],
                        "回忆版" if q["year"] == 2027 else "历年真题",
                        board["subject"],
                        idx,
                        board["name"],
                        gp,
                        idx + 1,
                        len(rows) + 1,
                        "、".join("第" + str(x) + "题" for x in q["shared"]),
                        "是" if q["old"] else "",
                        "、".join("操作系统 · " + x[1] for x in q["extra"]),
                    ]
                )
    with (OUT / "408大观·逐题索引.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as fh:
        w = csv.writer(fh)
        w.writerow(heads)
        for row in sorted(rows):
            w.writerow(row)


def main():
    emitall = len(sys.argv) == 1
    wantzip = emitall or "zip" in sys.argv
    if wantzip:
        z = zipfile.ZipFile(
            OUT / "408大观·分专题原版式.zip",
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=5,
            allowZip64=True,
        )
    for ans in [False, True]:
        t = time.time()
        art = Art(ans)
        print("准备", variant(ans), len(art.flat), flush=True)
        if not ans:
            csvfile(art)
        if wantzip or "boards" in sys.argv:
            doc, m = art.base()
            print(
                "组版完成",
                len(set(tuple(x["page"]) for x in m)),
                "种页面尺寸",
                time.time() - t,
                flush=True,
            )
            if wantzip:
                split(art, doc, m, z)
            if emitall or "boards" in sys.argv:
                emit(art, doc, m)
            doc.close()
        if emitall or "single" in sys.argv:
            book(art)
        print(variant(ans), "done", time.time() - t, flush=True)
    if wantzip:
        z.close()


if __name__ == "__main__":
    main()
