import hashlib
import re
import sys
from collections import Counter, defaultdict
from unicodedata import normalize

import numpy as np
import pymupdf as f
import pypdfium2 as pdfium
from build import BOT, DRAFT, PREP, label, number
from PIL import Image, ImageDraw
from plan import INNER, OUTER, TMP, TOP, WIDTH, H, Source, W, dump, read
from pypdf import PdfReader
from reportlab.lib.units import mm


def chars(text):
    return Counter(c for c in normalize("NFKC", text) if not c.isspace())


def gray(page, scale, clip=None, matrix=None):
    return page.get_pixmap(
        matrix=matrix or f.Matrix(scale, scale),
        clip=clip,
        colorspace=f.csGRAY,
        alpha=False,
    )


def compare(actual, want, scale=1.5):
    """Align independent rasters in output page coordinates, so subpixel offsets are preserved."""
    xa, ya, xb, yb = f.Rect(actual.irect) & f.Rect(want.irect)
    xa, ya, xb, yb = map(int, (xa, ya, xb, yb))

    def cropped(im):
        a = np.frombuffer(im.samples, dtype=np.uint8).reshape(im.height, im.width)
        return a[ya - im.y : yb - im.y, xa - im.x : xb - im.x].astype(np.float32)

    a = cropped(actual)
    b = cropped(want)
    if not a.size:
        return (1.0, 0, 0)
    a = 1.0 - a / 255.0
    b = 1.0 - b / 255.0
    total = max(1.0, b.sum())
    return float(np.abs(a - b).sum() / total), float(a.sum()), float(total)


def proof(pdf_path, layout=PREP, proof_dir=TMP):
    doc = f.open(pdf_path)
    other = pdfium.PdfDocument(pdf_path)
    metadata = read(layout)
    compact = metadata.get("compact", False)
    if compact:
        assert all(rows for rows in metadata["pages"])
        assert len(metadata["pages"]) == metadata["total"] - metadata["front"] - 2
    reader = PdfReader(pdf_path)
    source = Source()
    assert len(doc) == len(other) == len(reader.pages) == metadata["total"]
    assert (
        reader.trailer["/Root"]["/ViewerPreferences"]["/Duplex"]
        == "/DuplexFlipLongEdge"
    )
    assert reader.trailer["/Root"]["/ViewerPreferences"]["/PrintScaling"] == "/None"
    assert doc.get_toc() == metadata["toc"]
    assert not doc.embfile_count()
    assert not reader.get_fields()
    rows = metadata["q"]
    layers = metadata["layers"]
    assert [q["serial"] for q in rows] == list(range(1, 894))
    assert [(q["id"], q["idx"], q["g"]) for q in rows] == [
        (q["id"], q["idx"], q["g"]) for q in source.q
    ]
    assert sorted(q["id"] for q in rows) == sorted(q["id"] for q in source.q)
    assert sum(q["year"] == 2027 for q in rows) == 47
    assert sum(q["app"] for q in rows) == 133
    assert sum(not q["app"] for q in rows) == 760
    groups = defaultdict(list)
    for lay in layers:
        groups[lay["serial"]].append(lay)
    expectedlinks = defaultdict(list)
    for l in metadata["fields"]:
        expectedlinks[l["page"]].append(l)
    allbounds = defaultdict(list)
    issue_text = []
    pixstats = []
    diffissues = []
    renderissues = []
    dark = Counter()
    seen = Counter()
    expmarks = defaultdict(Counter)
    for q in rows:
        expmarks[q["page"]][(str(q["year"]), f"{q['n']:02}")] += 1
        if q["end"] != q["page"]:
            expmarks[q["end"]][(str(q["year"]), f"{q['n']:02}")] += 1
    found_answers = []
    selected = {
        1,
        2,
        3,
        4,
        5,
        7,
        12,
        25,
        51,
        63,
        73,
        96,
        111,
        136,
        152,
        168,
        169,
        190,
        191,
        199,
        210,
        237,
        278,
        279,
        283,
        343,
        354,
        386,
        410,
        417,
        418,
        419,
        428,
        429,
        432,
        433,
        434,
        435,
        436,
    }
    if compact:
        selected = {1, 2, 3, 7, 29, 47, 68, metadata["total"] - 1, metadata["total"]}
        for q in rows:
            if q["split"]:
                selected.update([q["page"], q["end"]])
        for subject in metadata["subjects"]:
            selected.update([subject["start"], subject["end"]])
    sheet = None
    sheetnum = 0
    for idx, (p, r) in enumerate(zip(doc, reader.pages), 1):
        assert abs(p.rect.width - W) < 0.001 and abs(p.rect.height - H) < 0.001, (
            idx,
            p.rect,
        )
        assert r.rotation == 0 and tuple(r.mediabox) == tuple(r.cropbox)
        assert not p.first_annot and not p.first_widget
        assert number(idx) in p.get_text(clip=f.Rect(0, 802, W, 823)).split()
        txt = p.get_text()
        if re.search(r"参考答案|参考解答|【解析】|答案\s+[A-D]\s*$", txt, re.M):
            found_answers.append(idx)
        markers = Counter()
        for line in txt.splitlines():
            m = re.match(r"^(20[012]\d) 年第 (\d\d) 题", line)
            if m:
                markers[m.groups()] += 1
        if markers != expmarks[idx]:
            raise AssertionError((idx, markers, expmarks[idx]))
        links = p.get_links()
        assert len(links) == len(expectedlinks[idx]), (
            idx,
            len(links),
            len(expectedlinks[idx]),
        )
        for record, link in zip(expectedlinks[idx], links):
            assert (
                link["kind"] == f.LINK_GOTO
                and link["page"] + 1 == record["to"]
                and abs(link["to"].y - max(0, record["y"] - 35)) < 0.02
            ), (idx, record, link)
            assert max(abs(a - b) for a, b in zip(link["from"], record["box"])) < 0.02
        # The second rendering engine proof uses monochrome at the same page count and size.
        pg = other[idx - 1]
        assert abs(pg.get_width() - W) < 0.01 and abs(pg.get_height() - H) < 0.01
        bim = pg.render(scale=0.44, grayscale=True)
        img = bim.to_pil().convert("L")
        ink = np.asarray(img) < 145
        dark[idx] = int(ink.sum())
        if dark[idx] < 31:
            renderissues.append((idx, dark[idx]))
        if idx in selected:
            scale = 1.35
            full = pg.render(scale=scale, grayscale=True)
            full.to_pil().save(proof_dir / f"proof-{idx:03}.png")
            full.close()
        if (idx - 1) % 30 == 0:
            sheet = Image.new("L", (6 * 205, 5 * 297), 216)
            sheetnum += 1
        slot = (idx - 1) % 30
        x = slot % 6 * 205
        y = slot // 6 * 297
        img.thumbnail((195, 276), Image.Resampling.LANCZOS)
        sheet.paste(img, (x + 5, y + 4))
        ImageDraw.Draw(sheet).text((x + 7, y + 281), number(idx), fill=34)
        if idx % 30 == 0 or idx == len(doc):
            sheet.save(proof_dir / f"pages-{sheetnum:02}.jpg", quality=90)
        bim.close()
        pg.close()
    for q in rows:
        page = doc[q["page"] - 1]
        s = source.byid[q["id"]]
        box = f.Rect(
            INNER if q["page"] % 2 else OUTER,
            q["y"] - 7,
            W - (OUTER if q["page"] % 2 else INNER),
            q["y"] + 20,
        )
        region = page.get_text(clip=box)
        assert label(q) in region, (q["id"], region)
        assert (q["year"] == 2027) == ("（回忆版）" in region), (q["id"], region)
        assert f"{q['points']} 分" in region and q["g"] in region, (q["id"], region)
        assert (("选择题" if compact else "选项") in region) == (not q["app"])
        if q["end"] != q["page"]:
            assert (
                q["app"]
                and (compact or q["page"] % 2 == 0)
                and q["end"] == q["page"] + 1
            )
            txt = doc[q["end"] - 1].get_text(clip=f.Rect(0, 65, W, 97))
            assert label(q) in txt and ("续" if q["split"] else "作答") in txt
        parts = groups[q["serial"]]
        assert parts[0]["page"] == q["page"]
        assert len(parts) == (2 if q["split"] else 1)
        if q["split"]:
            assert (
                parts[0]["part"] == "first"
                and parts[1]["part"] == "last"
                and parts[1]["page"] == q["end"]
            )
            assert abs(parts[0]["src"][3] - parts[1]["src"][1]) < 1e-4
        else:
            assert parts[0]["part"] == "full"
        assert q["clip"] == s["clip"]
        assert (
            parts[0]["src"][0],
            parts[0]["src"][1],
            parts[-1]["src"][2],
            parts[-1]["src"][3],
        ) == tuple(s["clip"])
        original = source.docs[s["src"]][s["ix"]]
        originaltext = original.get_text(clip=f.Rect(q["clip"]))
        if not q["app"]:
            assert all(re.search(k + r"\.", originaltext) for k in "ABCD"), q["id"]
        imported = []
        for layer in parts:
            dp, sc = layer["page"], layer["scale"]
            p = doc[dp - 1]
            cr, dr = f.Rect(layer["src"]), f.Rect(layer["dest"])
            assert layer["idx"] == s["ix"] and layer["key"] == s["src"]
            lm = INNER if dp % 2 else OUTER
            min_body_y = (
                metadata["top"] + metadata["tag_height"] - 0.01
                if compact
                else TOP + 26.9
            )
            assert (
                lm - 0.01 <= dr.x0 <= dr.x1 <= lm + WIDTH + 0.01
                and min_body_y <= dr.y0 < dr.y1 <= BOT + 0.01
            ), (q["id"], dp, dr)
            allbounds[dp].append((q["id"], dr))
            imported.append(p.get_text(clip=dr + (-0.03, -0.03, 0.03, 0.03)))
            comparisons = []
            # Two sizes distinguish subpixel font snapping from actual missing or altered ink.
            for pixscale in (1.55, 1.75, 2.0):
                actual = gray(p, pixscale, dr)
                m = f.Matrix(
                    sc * pixscale,
                    0,
                    0,
                    sc * pixscale,
                    (dr.x0 - cr.x0 * sc) * pixscale,
                    (dr.y0 - cr.y0 * sc) * pixscale,
                )
                want = gray(original, pixscale, cr, m)
                check = compare(actual, want)
                comparisons.append(check)
                if check[0] <= 0.064 and check[1] >= 20:
                    break
            di, ndark, origdark = min(comparisons, key=lambda t: (t[1] < 20, t[0]))
            pixstats.append(di)
            if di > 0.064 or ndark < 20:
                diffus = dict(
                    q=q["id"],
                    page=dp,
                    part=layer["part"],
                    ratio=di,
                    actual=ndark,
                    expected=origdark,
                )
                diffissues.append(diffus)
        outtext = "\n".join(imported)
        if chars(outtext) != chars(originaltext):
            mx = chars(originaltext)
            nx = chars(outtext)
            issue_text.append(
                dict(
                    id=q["id"],
                    page=q["page"],
                    missing=dict(mx - nx),
                    extra=dict(nx - mx),
                    source=originaltext,
                    output=outtext,
                )
            )
        seen[q["id"]] += 1
    for pn, items in allbounds.items():
        ordered = sorted(items, key=lambda item: item[1].y0)
        for (a, aa), (b, bb) in zip(ordered, ordered[1:]):
            assert aa.y1 + 20 <= bb.y0, (pn, a, b, aa, bb)
    assert seen == Counter(q["id"] for q in rows)
    if not compact:
        assert sum(p[0] == "left" for p in metadata["pages"]) == sum(
            p[0] == "right" for p in metadata["pages"]
        )
    stats = dict(
        file=str(pdf_path),
        sha256=hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
        pages=len(doc),
        questions=len(rows),
        spreads=sum(q["end"] != q["page"] for q in rows),
        split=[q["id"] for q in rows if q["split"]],
        height_mm=round(H / mm, 4),
        width_mm=round(W / mm, 4),
        links=len(metadata["fields"]),
        subjects=metadata["subjects"],
        text_differences=issue_text,
        pixel_differences=diffissues,
        answer_flags=found_answers,
        render_flags=renderissues,
        rendered_pages=len(dark),
        raster_max_relative_change=max(pixstats),
    )
    dump(proof_dir / "verification.json", stats)
    print(
        {
            k: v
            for k, v in stats.items()
            if k not in ("text_differences", "pixel_differences")
        }
    )
    print(
        "Text differences:",
        [(v["id"], v["missing"], v["extra"]) for v in issue_text][:30],
        len(issue_text),
    )
    print(
        "Raster differences:",
        sorted(diffissues, key=lambda a: -a["ratio"])[:16],
        len(diffissues),
    )
    assert not issue_text and not diffissues and not found_answers and not renderissues


if __name__ == "__main__":
    if "compact" in sys.argv:
        import compact

        proof(compact.DRAFT, compact.LAYOUT, compact.PROOF)
    else:
        proof(DRAFT)
