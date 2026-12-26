"""大观版面。题干与解答均嵌为独立的 PDF Form，保留文字与细线。"""

import io
import json

import pymupdf as f
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from boards import T, get_boards
from packing import (
    ANSWER_GAP,
    BODY_SCALE,
    CH,
    CW,
    INSET,
    TAB,
    TOP,
    bottom_pad,
    canvas,
    pack,
)

W, H = 1366, 1024
WHITE = "#FFFFFF"
BLUE = "#003EB3"
RED = "#FF0000"
BG = "#F2F2F2"
PARENT = "#EEF5EE"
pdfmetrics.registerFont(TTFont("Ping", "C:/Windows/Fonts/msyh.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("PingB", "C:/Windows/Fonts/msyhbd.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("Helv", "C:/Windows/Fonts/arial.ttf"))


def label(q):
    return f"{q['year']}年 408 第{q['n']}题" + (
        "（回忆版）" if q["year"] == 2027 else ""
    )


def variant(ans):
    return "有答案版" if ans else "无答案版"


def fromfile(q, kind):
    return ("recall" if q["year"] == 2027 else "cards") + kind


def data_index(q):
    return (q["year"] - 2009) * 47 + q["n"] - 1 if q["year"] != 2027 else q["n"] - 1


def px(rect):
    x, y, w, h = rect
    return f.Rect(x, y, x + w, y + h)


def nice(v):
    return round(v, 4)


def convert(box):
    return [nice(x) for x in box]


def make_region(doc, idx):
    p = doc[idx]
    top = 9.5
    bottom = p.rect.height - 9.5
    left = 130
    right = 610
    for op, b in p.get_bboxlog():
        if min(b) < -10000 or max(b) > 10000:
            continue
        if op in ("fill-text", "stroke-text", "fill-image", "fill-path", "stroke-path"):
            left = min(left, b[0] - 0.5)
            right = max(right, b[2] + 0.5)
            top = min(top, b[1] - 0.5)
            bottom = max(bottom, b[3] + 0.5)
    assert left >= 0 and right <= 740 and top > 0 and bottom < p.rect.height, (
        idx,
        left,
        top,
        right,
        bottom,
        p.rect,
    )
    return [left, top, right, bottom]


class Panel:
    def __init__(self, c, h):
        self.c = c
        self.h = h

    def box(self, x, y, w, h, fill=None, stroke=None, sw=0.6, rad=0):
        c = self.c
        if fill:
            c.setFillColor(HexColor(fill))
        if stroke:
            c.setStrokeColor(HexColor(stroke))
            c.setLineWidth(sw)
        if rad:
            c.roundRect(
                x,
                self.h - y - h,
                w,
                h,
                rad,
                stroke=int(bool(stroke)),
                fill=int(bool(fill)),
            )
        else:
            c.rect(
                x, self.h - y - h, w, h, stroke=int(bool(stroke)), fill=int(bool(fill))
            )

    def txt(self, x, y, s, size, col="#101010", font="Ping", how="left", mw=None):
        c = self.c
        if mw:
            n = pdfmetrics.stringWidth(s, font, size)
            if n > mw:
                size *= mw / n
        c.setFont(font, size)
        c.setFillColor(HexColor(col))
        fn = {
            "left": c.drawString,
            "mid": c.drawCentredString,
            "right": c.drawRightString,
        }[how]
        fn(x, self.h - y - size * 0.366, s)

    def track(self, x, y, w, h, name, outer=False, shade=False):
        fill = PARENT if outer else ("#F7EFF0" if shade else "#F2F6F2")
        self.box(x, y, w, h, fill, "#808D82" if outer else "#8A918B", 1.16, 12)
        tw = min(w - 29, max(CW, pdfmetrics.stringWidth(name, "Ping", 31) + 70))
        self.box(
            x + 1,
            y + 0.6,
            tw - 1,
            TAB,
            "#E9EFE9" if outer else ("#F1E9EA" if shade else "#EBF0EB"),
            rad=6,
        )
        self.txt(x + 19, y + TAB / 2, name, 31.0, mw=tw - 41)
        self.c.setStrokeColor(HexColor("#525B66"))
        self.c.setLineWidth(1.55)
        cx = x + w - 16
        cy = self.h - y - 16
        self.c.circle(cx, cy, 10.3, stroke=1, fill=0)
        self.c.line(cx - 6.3, cy, cx + 6.3, cy)

    def head(self, x, y, w, h, q):
        color = RED if q["year"] == 2027 else BLUE
        self.box(x, y, w, h, WHITE, color, 1.75, 10.8)
        self.box(x, y, w, CH, color, rad=10.5)
        self.box(x, y + CH / 2, w, CH / 2 + 0.25, color)
        self.txt(x + 22, y + CH / 2 - 1, label(q), 22.8, WHITE)
        self.txt(
            x + w - 22,
            y + CH / 2 - 0.5,
            str(q["points"]) + " 分",
            19.0,
            WHITE,
            how="right",
        )


class Art:
    def __init__(self, ans, boards=None):
        self.boards = boards or get_boards()
        self.flat = [q for b in self.boards for g in b["groups"].values() for q in g]
        self.ans = ans
        self.kinds = "qa" if ans else "q"
        self.docs = {
            s + k: f.open(T / (s + k + ".pdf"))
            for s in ["cards", "recall"]
            for k in self.kinds
        }
        self.clips = {}
        self.heights = {}
        self.base_content = {}
        previous = T / "clips.json"
        cached = json.loads(previous.read_text("utf8")) if previous.exists() else {}
        for q in self.flat:
            total = 0.0
            for kind in self.kinds:
                key = fromfile(q, kind)
                ix = data_index(q)
                tag = str((T / (key + ".pdf")).stat().st_mtime_ns) + str(ix) + key
                if tag not in cached:
                    cached[tag] = make_region(self.docs[key], ix)
                clip = f.Rect(cached[tag])
                self.clips[q["id"], kind] = clip
                total += clip.height * 480 / clip.width
            self.base_content[q["id"]] = total
            self.heights[q["id"]] = (
                CH
                + TOP
                + total * BODY_SCALE
                + (ANSWER_GAP if ans else 0.0)
                + bottom_pad(q, ans)
            )
        previous.write_text(json.dumps(cached), "utf8")

    def draw(self, page, q, x, y, s=1.0, gap=12.0):
        pos = y
        out = []
        for k in self.kinds:
            clip = self.clips[q["id"], k]
            h = 480 * clip.height / clip.width * s
            r = f.Rect(x, pos, x + 480 * s, pos + h)
            page.show_pdf_page(
                r,
                self.docs[fromfile(q, k)],
                data_index(q),
                clip=clip,
                overlay=True,
                keep_proportion=True,
            )
            out.append(convert(r))
            pos = r.y1 + gap * s
        return out

    def board(self, b, c):
        w, h, frames, cards = pack(b, self.heights)
        scale = 1.0
        pw, ph, xo, yo = canvas(w, h, cards)
        assert max(pw, ph) < 14400
        c.setPageSize((pw, ph))
        panel = Panel(c, ph)
        panel.box(0, 0, pw, ph, BG)
        c.saveState()
        c.translate(xo, ph - yo - h)
        p = Panel(c, h)
        p.track(0, 0, w, h, b["subject"] + "　" + b["name"], True)
        p.txt(
            w - 61,
            42,
            f"{b['n']} 题　 /　 {b['idx']:02}",
            19.5,
            "#52625C",
            how="right",
            font="Ping",
        )

        def cr(x, y, a, b):
            return convert(
                (
                    xo + x * scale,
                    yo + y * scale,
                    xo + (x + a) * scale,
                    yo + (y + b) * scale,
                )
            )

        bp = {
            "subject": b["subject"],
            "name": b["name"],
            "idx": b["idx"],
            "part": b["part"],
            "count": b["n"],
            "scale": scale,
            "page": [0, 0, pw, ph],
            "outer": cr(0, 0, w, h),
            "title": cr(0, 0, w, TAB),
            "groups": [],
            "cards": [],
        }
        for name, x, y, a, ht in frames:
            p.track(x, y, a, ht, name, shade=name.startswith("历史考点"))
            bp["groups"].append(
                {"name": name, "box": cr(x, y, a, ht), "title": cr(x, y, a, TAB)}
            )
        for q, x, y, a, ht in cards:
            p.head(x, y, a, ht, q)
            bp["cards"].append(
                {
                    "id": q["id"],
                    "g": q["group"],
                    "box": cr(x, y, a, ht),
                    "title": cr(x, y, a, CH),
                    "x": xo + x + INSET,
                    "y": yo + y + CH + TOP,
                }
            )
        c.restoreState()
        c.showPage()
        return bp

    def base(self):
        b = io.BytesIO()
        c = Canvas(b, pagesize=(W, H), pageCompression=1, invariant=1)
        metas = [self.board(br, c) for br in self.boards]
        c.save()
        doc = f.open(stream=b.getvalue(), filetype="pdf")
        mapping = {q["id"]: q for q in self.flat}
        for i, m in enumerate(metas):
            p = doc[i]
            for card in m["cards"]:
                q = mapping[card["id"]]
                card["regions"] = self.draw(
                    p, q, card["x"], card["y"], BODY_SCALE, ANSWER_GAP / BODY_SCALE
                )
        return doc, metas
