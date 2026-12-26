"""成品核验。每个卡片内容都从最终 PDF 回读，不依赖页数推断。"""

import collections
import csv
import itertools
import math
import re
import sys
import zipfile

import pymupdf as f
from PIL import Image

from boards import T, subjects
from pdfdraw import Art, data_index, fromfile, label, variant
from publish import (
    OUT,
    PUB,
    SUP,
    boardlinks,
    destination_outline,
    readmeta,
    wrap,
    writemeta,
)

OUTCHECK = T / "checks"
OUTCHECK.mkdir(exist_ok=True)


def nows(s):
    return re.sub(r"[\s\u200b\u00ad]+", "", s)


def matching(rect, expected, eps=0.012):
    return max(abs(a - b) for a, b in zip(rect, expected)) <= eps


def inrect(inside, outer):
    return f.Rect(inside) in f.Rect(outer)


def separate(boxes):
    for a, b in itertools.combinations(boxes, 2):
        assert not f.Rect(a).intersects(f.Rect(b)), (a, b)


def validate_navigation(d, p, z, expected):
    x = {d.page_xref(i): i for i in range(len(d))}
    assert len(z) == len(expected), (p.number, len(z), len(expected))
    for one, (hit, n, target) in zip(z, expected):
        assert one["kind"] == 1 and one["page"] == n and matching(one["from"], hit), (
            p.number,
            one,
        )
        assert inrect(hit, p.rect) and f.Rect(hit).get_area() > 0
        raw = d.xref_get_key(one["xref"], "Dest")[1]
        assert x[int(re.match(r"\[\s*(\d+)", raw)[1])] == n
        if target:
            ph = d[n].rect.height
            assert inrect(target, d[n].rect)
            v = [
                float(t)
                for t in re.findall(r"[0-9]+(?:\.[0-9]+)?", raw.split("/FitR")[1])
            ]
            assert matching(
                v, [target[0], ph - target[3], target[2], ph - target[1]]
            ), (v, target)
        else:
            assert "/Fit" in raw and "/FitR" not in raw


def verify_toc(d, expected):
    refs = d.get_outline_xrefs()
    bookmarks = d.get_toc()
    assert len(refs) == len(expected) == len(bookmarks)
    for element, ref, (level, title, i, target) in zip(bookmarks, refs, expected):
        assert element == [level, title, i + 1], (element, level, title, i)
        raw = d.xref_get_key(ref, "A")[1]
        assert re.search("/D\\[\\s*" + str(d.page_xref(i)) + " 0 R", raw), raw
        if target:
            ph = d[i].rect.height
            assert inrect(target, d[i].rect)
            v = [
                float(t)
                for t in re.findall(r"[0-9]+(?:\.[0-9]+)?", raw.split("/FitR")[1])
            ]
            assert matching(
                v, [target[0], ph - target[3], target[2], ph - target[1]]
            ), (v, target)


def no_spoilers(t):
    assert not re.search(
        "参考解答|答案[　 ]+[ABCD]|【评分说明】|【解析】|【参考答案】|大纲）", t
    )


def norm(p, rect):
    return nows(p.get_text(clip=f.Rect(rect) + (-0.15, -0.15, 0.15, 0.15)))


def check(a):
    ans = a.ans
    suffix = "a" if ans else "q"
    d = f.open(PUB / ("408大观·" + variant(ans) + ".pdf"))
    single = f.open(SUP / ("408大观·逐题阅读·" + variant(ans) + ".pdf"))
    assert not d.is_repaired and not single.is_repaired
    assert len(d) == 48 and len(single) == 893
    keys = {r["id"]: r for r in a.flat}
    assert set(keys) == {f"{y}-{n:02}" for y in range(2009, 2028) for n in range(1, 48)}
    assert sum(1 for q in a.flat if q["n"] <= 40) == 760
    assert all(
        sum(q["points"] for q in a.flat if q["year"] == y) == 150
        for y in range(2009, 2028)
    )
    assert sum(1 for q in a.flat if q["old"]) == 4
    meta = readmeta(T / f"boards-{suffix}.json")
    mm = readmeta(T / f"single-{suffix}.json")
    order = [c["id"] for b in meta for c in b["cards"]]
    assert order == [q["id"] for q in a.flat] == [r["id"] for r in mm]
    assert all(
        len(qs) > 0 and [q["id"] for q in qs] == sorted(q["id"] for q in qs)
        for b in a.boards
        for qs in b["groups"].values()
    )
    assert len(meta) == 46 and sum(len(m["groups"]) for m in meta) == 234
    lookup = {
        c["id"]: (b["idx"], wrap(c["box"], b["scale"] * 7))
        for b in meta
        for c in b["cards"]
    }
    # 实际 PDF 上的 893 个索引格，各自应落在相同原题的可见框内。
    year = d[47]
    yz = year.get_links()
    assert len(yz) == 894
    hits = [([1110, 49, 1321, 95], 0, None)]
    for i, id in enumerate(sorted(keys)):
        x = 121 + i % 47 * 25.55
        y = 254 + i // 47 * 33
        no, target = lookup[id]
        hits.append(([x, y, x + 25.55, y + 33], no, target))
    yrwords = year.get_text("words")
    groups = {}
    for x, y, b, r, t, *_ in yrwords:
        if (
            t.isdigit()
            and (y + r) / 2 >= 254
            and (y + r) / 2 < 881
            and (x + b) / 2 >= 121
        ):
            ix = int(((x + b) / 2 - 121) / 25.55)
            iy = int(((y + r) / 2 - 254) / 33)
            groups[iy * 47 + ix] = int(t)
    assert len(groups) == 893, len(groups)
    assert all(groups[i] == lookup[id][0] for i, id in enumerate(sorted(keys)))
    validate_navigation(d, year, yz, hits)
    front = d[0].get_links()
    assert (
        len(front) == 51
        and front[0]["page"] == 47
        and all(h["kind"] == 1 for h in front)
    )
    r = 1
    for sub in subjects:
        bb = [b for b in a.boards if b["subject"] == sub]
        assert front[r]["page"] == bb[0]["idx"]
        for j, b in enumerate(bb):
            assert front[r + j + 1]["page"] == b["idx"] and b["name"].replace(
                " ", ""
            ) in norm(d[0], front[r + j + 1]["from"])
        r += len(bb) + 1
    toc = [
        (1, "专题目录", 0, None),
        (1, "年份与题号索引", 47, None),
    ] + destination_outline(meta, {b["idx"]: b["idx"] for b in meta}, 2, a.flat)
    verify_toc(d, toc)
    stoc = []
    subject = ""
    nu = 0
    for b in a.boards:
        if subject != b["subject"]:
            subject = b["subject"]
            stoc.append((1, subject, nu, None))
        stoc.append((2, f"{b['idx']:02}　{b['name']}", nu, None))
        for group, qs in b["groups"].items():
            stoc.append((3, group, nu, None))
            for q in qs:
                stoc.append((4, label(q), nu, None))
                nu += 1
    verify_toc(single, stoc)
    dif = []
    count = 0
    totlinks = len(front) + len(yz)
    texts = {}
    for idx, b in enumerate(meta, 1):
        page = d[idx]
        assert b["idx"] == idx and b["count"] == len(b["cards"])
        assert matching(page.rect, b["page"]) and inrect(b["outer"], page.rect)
        assert all(inrect(g["box"], b["outer"]) for g in b["groups"])
        assert page.rect.width > 1366 and page.rect.height > 1024 and b["scale"] == 1.0
        assert all(abs(f.Rect(c["box"]).width - 640) < 0.01 for c in b["cards"])
        title = norm(page, b["title"])
        assert nows(b["name"]) in title, (idx, b["name"], title)
        lg = page.get_links()
        validate_navigation(d, page, lg, boardlinks(b, idx, 47))
        totlinks += len(lg)
        assert len([r for r in page.get_xobjects() if not r[2]]) == b["count"] * len(
            a.kinds
        )
        for key in ["cards", "groups"]:
            boxes = [r["box"] for r in b[key]]
            separate(boxes)
            assert all(inrect(bx, page.rect) for bx in boxes)
        for g in b["groups"]:
            assert nows(g["name"]) in norm(page, g["title"]), (
                g["name"],
                norm(page, g["title"]),
            )
            assert not f.Rect(g["box"]).intersects(f.Rect(b["title"]))
        if not ans:
            no_spoilers(page.get_text())
        for c in b["cards"]:
            q = keys[c["id"]]
            id = c["id"]
            row = mm[count]
            g = next(t for t in b["groups"] if t["name"] == q["group"])
            assert inrect(c["box"], g["box"]) and c["box"][1] > g["title"][3]
            assert all(inrect(r, c["box"]) for r in c["regions"])
            assert len(c["regions"]) == len(row["regions"]) == len(a.kinds)
            separate([c["title"]] + c["regions"])
            assert nows(label(q)) + str(q["points"]) + "分" == norm(page, c["title"]), (
                id,
                norm(page, c["title"]),
            )
            sp = single[count]
            assert len([r for r in sp.get_xobjects() if not r[2]]) == len(a.kinds)
            assert nows(label(q)) in norm(sp, [20, 3, 355, 47])
            assert all(
                inrect(r, sp.rect) and r[3] <= sp.rect.height - 42
                for r in row["regions"]
            )
            if not ans:
                no_spoilers(sp.get_text())
            for ki, k in enumerate(a.kinds):
                card = a.docs[fromfile(q, k)][data_index(q)]
                ref = nows(card.get_text(clip=a.clips[id, k]))
                core = norm(page, c["regions"][ki])
                small = norm(sp, row["regions"][ki])
                if ref != core or ref != small:
                    dif.append(
                        [
                            id + k,
                            len(ref),
                            len(core),
                            len(small),
                            "".join(
                                (
                                    collections.Counter(ref) - collections.Counter(core)
                                ).keys()
                            )[:25],
                            "".join(
                                (
                                    collections.Counter(ref)
                                    - collections.Counter(small)
                                ).keys()
                            )[:25],
                        ]
                    )
                assert len(core) > 6
                if k == "q":
                    texts[id] = core
                    if q["n"] <= 40:
                        assert all(x + "." in core for x in "ABCD")
                elif q["n"] <= 40:
                    assert core.startswith("答案" + q["a"]) and len(core) > 12
                else:
                    assert core.startswith("参考解答") and len(core) > 18
            count += 1
            if not sp.get_pixmap(
                matrix=f.Matrix(0.47, 0.47), colorspace=f.csGRAY
            ).samples.count(255) < 0.997 * (
                math.ceil(sp.rect.width * 0.47) * math.ceil(sp.rect.height * 0.47)
            ):
                raise ValueError(id + " blank")
    assert count == 893
    print(variant(ans), "links", totlinks, "diff", len(dif), dif[:10], flush=True)
    writemeta(OUTCHECK / f"diff{suffix}.json", dif)
    assert not dif
    for side in range(4):
        frame = Image.new("RGB", (1440, 3 * 272), "#e1e5e8")
        for i in range(12):
            pn = side * 12 + i
            p = d[pn]
            sc = min(1050 / p.rect.width, 780 / p.rect.height)
            pix = p.get_pixmap(matrix=f.Matrix(sc, sc))
            assert not pix.is_monochrome
            pic = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            pic.thumbnail((353, 263))
            frame.paste(pic, (5 + 360 * (i % 4), 4 + 272 * (i // 4)))
        frame.save(OUTCHECK / f"{suffix}{side}.png")
    d.close()
    single.close()
    return texts, dict(
        toc=len(toc),
        singletoc=len(stoc),
        links=totlinks,
        matched=count,
        boards=len(meta),
        groups=234,
    )


def zipcheck(a):
    seen = set()
    filename = OUT / "408大观·分专题原版式.zip"
    with zipfile.ZipFile(filename) as z:
        assert len(z.namelist()) == 92 and z.testzip() is None
        for ans in (False, True):
            suffix = "a" if ans else "q"
            d = f.open(PUB / ("408大观·" + variant(ans) + ".pdf"))
            meta = readmeta(T / f"boards-{suffix}.json")
            for i, b in enumerate(meta):
                path = (
                    "408大观分专题/"
                    + b["subject"]
                    + "/"
                    + variant(ans)
                    + f"/{b['idx']:02} {b['name']}·{variant(ans)}.pdf"
                )
                part = f.open(stream=z.read(path), filetype="pdf")
                assert len(part) == 1 and matching(part[0].rect, b["page"])
                assert nows(part[0].get_text()) == nows(d[i + 1].get_text()), path
                ztol = destination_outline([b], {i + 1: 0}, 1, a.flat, False)
                validate_navigation(
                    part, part[0], part[0].get_links(), boardlinks(b, 0)
                )
                verify_toc(part, ztol)
                for page in [part[0], d[i + 1]]:
                    assert len(
                        [entry for entry in page.get_xobjects() if not entry[2]]
                    ) == len(b["cards"]) * (1 + ans)
                sc = 1480 / max(part[0].rect.width, part[0].rect.height)
                assert (
                    part[0].get_pixmap(matrix=f.Matrix(sc, sc)).samples
                    == d[i + 1].get_pixmap(matrix=f.Matrix(sc, sc)).samples
                ), path
                seen.add(path)
                part.close()
            d.close()
    assert len(seen) == 92
    return len(seen)


def data_check(a):
    byid = {q["id"]: q for q in a.flat}
    assert "按字编址" in byid["2021-15"]["q"]
    assert "LRU" in byid["2012-17"]["q"]
    assert (
        sum(1 for q in a.flat if q["shared"]) == 19
        and sum(len(q["shared"]) for q in a.flat) == 20
    )
    index = OUT / "408大观·逐题索引.csv"
    with index.open(encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))[1:]
    assert len(rows) == 893
    assert [f"{r[0]}-{int(r[1]):02}" for r in rows] == sorted(byid)
    for r in rows:
        assert (
            a.flat[int(r[9]) - 1]["id"] == f"{r[0]}-{int(r[1]):02}"
            and int(r[8]) == int(r[5]) + 1
        )
    return dict(
        shared=sum(1 for q in a.flat if q["shared"]),
        alternate_topics=sum(1 for q in a.flat if q["extra"]),
    )


if __name__ == "__main__":
    report = {}
    a = Art(1)
    print("shared count", sum(1 for q in a.flat if q["shared"]), flush=True)
    report.update(data_check(a))
    stems = []
    for opt in (False, True):
        texts, r = check(a if opt else Art(0))
        report[variant(opt)] = r
        stems.append(texts)
    assert stems[0] == stems[1]
    if not "quick" in sys.argv:
        report["zip"] = zipcheck(a)
    writemeta(OUTCHECK / "report.json", report)
    print(report, flush=True)
