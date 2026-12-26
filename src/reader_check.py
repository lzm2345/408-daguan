"""让 PDFium 在链接中心实际命中注释，取回目标区域，独立于 PDF 生成端复查。"""

import ctypes as ct
import json
from pathlib import Path

import pypdfium2 as pf
import pypdfium2.raw as raw

T = Path("tmp")
OUT = Path("output")
report = {}
for yes, fl in [("有", "a"), ("无", "q")]:
    book = pf.PdfDocument(str(OUT / "pdf" / ("408大观·" + yes + "答案版.pdf")))
    pages = [book[i] for i in range(48)]
    meta = json.loads((T / f"boards-{fl}.json").read_text("utf8"))
    lookup = {c["id"]: (b["idx"], c) for b in meta for c in b["cards"]}
    hits = [0, 0]

    def test(page, x, y, dest, box=None, pad=0):
        p = pages[page]
        h = p.get_height()
        a = raw.FPDFLink_GetLinkAtPoint(p, x, h - y)
        assert a, (page, x, y)
        d = raw.FPDFLink_GetDest(book, a)
        assert raw.FPDFDest_GetDestPageIndex(book, d) == dest, (page, x, y, dest)
        n = ct.c_ulong(0)
        ps = (ct.c_float * 4)()
        typ = raw.FPDFDest_GetView(d, ct.byref(n), ps)
        if box:
            dh = pages[dest].get_height()
            rx, by, xx, ty = list(ps)
            ctbox = [rx, dh - ty, xx, dh - by]
            assert n.value == 4 and typ == raw.PDFDEST_VIEW_FITR
            for i in range(4):
                assert abs(ctbox[i] - box[i] - (pad if i >= 2 else -pad)) < 0.012, (
                    page,
                    ctbox,
                    box,
                )
            hits[1] += 1
        else:
            assert typ == raw.PDFDEST_VIEW_FIT
            hits[0] += 1

    test(0, 1190, 182, 47)
    for g, subject in enumerate(dict.fromkeys(z["subject"] for z in meta)):
        arr = [z for z in meta if z["subject"] == subject]
        test(0, 45 + 323 * g + 94, 252, arr[0]["idx"])
        for j, b in enumerate(arr):
            test(0, 45 + 323 * g + 110, 226 + 61 + 41 * j + 17, b["idx"])
    for i, b in enumerate(meta, 1):
        p = pages[i]
        assert list(p.get_size()) == b["page"][2:]
        x, y, xx, yy = b["title"]
        test(i, x + 90, (y + yy) / 2, 0)
        test(i, xx - 75, (y + yy) / 2, 47)
        for g in b["groups"]:
            x, y, xx, yy = g["title"]
            test(i, x + 108, (y + yy) / 2, i, g["box"], 7)
            test(i, xx - 16, y + 16, i)
        for q in b["cards"]:
            x, y, xx, yy = q["title"]
            test(i, x + 85, (y + yy) / 2, i, q["box"], 6)
            test(i, xx - 52, (y + yy) / 2, i)
        if i in [1, 2, 30, 33, 43]:
            p.render(scale=1620 / max(p.get_size())).to_pil().save(
                T / f"checks/reader-{fl}-{i}.png"
            )
    for j in range(893):
        id = f"{2009 + j // 47}-{1 + j % 47:02}"
        dest, c = lookup[id]
        test(
            47,
            121 + (j % 47 + 0.5) * 25.55,
            254 + (j // 47 + 0.5) * 33,
            dest,
            c["box"],
            7,
        )
    test(47, 1210, 71, 0)
    assert sum(hits) == 3291
    report[fl] = dict(wholepage=hits[0], region=hits[1], total=sum(hits))
    print(yes, hits, flush=True)
    for p in pages:
        p.close()
    book.close()
(T / "checks/pdfium.json").write_text(json.dumps(report, indent=2), "utf8")
