import io
from itertools import groupby
from pathlib import Path

import pymupdf as f
from plan import (
    BOT,
    FILE,
    FRONT,
    INNER,
    OUTER,
    QHEAD,
    TMP,
    TOP,
    WIDTH,
    H,
    Source,
    dump,
    plan,
)
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

FONT = Path("C:/Windows/Fonts")
for name, file in [
    ("Book", "msyh.ttc"),
    ("BookB", "msyhbd.ttc"),
    ("Num", "arial.ttf"),
    ("NumB", "arialbd.ttf"),
]:
    pdfmetrics.registerFont(TTFont(name, str(FONT / file), subfontIndex=0))
INK = 0.09
DARK = 0.23
SECOND = 0.36
LIGHT = 0.62
HAIR = 0.77
PALE = 0.935
TINT = 0.965
COLS = ["数据结构", "计算机组成原理", "操作系统", "计算机网络"]
DRAFT = FILE
PREP = TMP / "layout.json"


def label(q):
    return f"{q['year']} 年第 {q['n']:02d} 题"


def number(i):
    return f"{i:03d}"


class Book:
    edition = "纸笔做题本"

    def __init__(self, s, items, subject_info):
        self.source = s
        self.items = items
        self.subject_info = subject_info
        self.total = FRONT + len(items) + 4
        self.memory = io.BytesIO()
        self.c = Canvas(self.memory, pagesize=A4, pageCompression=1, invariant=1)
        self.c.setTitle("408 大观｜A4 纸笔做题本")
        self.c.setSubject("2009-2026 年真题与 2027 年回忆版 · 四科 46 个专题 · 893 题")
        self.c.setViewerPreference("PrintScaling", "None")
        self.c.setViewerPreference("Duplex", "DuplexFlipLongEdge")
        self.layers = []
        self.fields = []
        self.catalog_map = {}
        for q in s.q:
            self.catalog_map.setdefault(q["idx"], q["page"])

    def begin(self, n):
        self.n = n
        self.x = INNER if n % 2 else OUTER
        self.r = self.x + WIDTH

    def end(self):
        self.c.showPage()

    def text(self, s, x, y, size=10, font="Book", g=INK, align="left", fit=None):
        c = self.c
        c.setFillGray(g)
        w = pdfmetrics.stringWidth(s, font, size)
        if fit and w > fit:
            size *= fit / w
        c.setFont(font, size)
        if align == "right":
            c.drawRightString(x, H - y, s)
        elif align == "center":
            c.drawCentredString(x, H - y, s)
        else:
            c.drawString(x, H - y, s)

    def rule(self, x0, x1, y, g=HAIR, w=0.46):
        self.c.setStrokeGray(g)
        self.c.setLineWidth(w)
        self.c.line(x0, H - y, x1, H - y)

    def vrule(self, x, y0, y1, g=HAIR, w=0.46):
        self.c.setStrokeGray(g)
        self.c.setLineWidth(w)
        self.c.line(x, H - y0, x, H - y1)

    def rect(self, x, y, w, h, g=TINT, stroke=None, sw=0.55):
        self.c.setFillGray(g if g is not None else 1)
        if stroke is not None:
            self.c.setStrokeGray(stroke)
            self.c.setLineWidth(sw)
        self.c.rect(
            x, H - y - h, w, h, stroke=int(stroke is not None), fill=int(g is not None)
        )

    def tick(self, x, y):
        self.rule(x, x + 3, y, 0.69, 0.44)

    def link(self, x0, y0, x1, y1, page, y=TOP):
        self.fields.append(dict(page=self.n, box=[x0, y0, x1, y1], to=page, y=y))

    def footer(self):
        self.rule(self.x, self.r, 799, g=0.69, w=0.55)
        if self.n % 2:
            self.text(f"408 大观  /  {self.edition}", self.x, 816, 8, g=SECOND)
            self.text(number(self.n), self.r, 817, 11, "NumB", align="right")
        else:
            self.text(number(self.n), self.x, 817, 11, "NumB")
            self.text(
                f"408 大观  /  {self.edition}", self.r, 816, 8, g=SECOND, align="right"
            )

    def prelim_header(self, title, sub):
        self.text(f"408 大观  /  A4 {self.edition}", self.x, 42, 9, "BookB")
        self.rule(self.x, self.r, 53, 0.28, 0.70)
        self.text(title, self.x, 95, 25, "BookB")
        self.text(sub, self.x, 118, 9.4, g=SECOND)

    def subject_table(self, y, home):
        self.text("科目", self.x + 9, y, 8.5, "BookB", SECOND)
        self.text("选择题", self.r - 162, y, 8.5, "BookB", SECOND, "right")
        self.text("综合题", self.r - 99, y, 8.5, "BookB", SECOND, "right")
        self.text("正文页码", self.r - 8, y, 8.5, "BookB", SECOND, "right")
        for i, row in enumerate(self.subject_info):
            top = y + 9 + i * 34
            self.rule(self.x, self.r, top, 0.72)
            self.text(row["name"], self.x + 9, top + 22, 12, "BookB")
            self.text(str(row["mc"]), self.r - 162, top + 22, 10, "Num", align="right")
            self.text(str(row["ap"]), self.r - 99, top + 22, 10, "Num", align="right")
            self.text(
                f"{number(row['start'])}–{number(row['end'])}",
                self.r - 8,
                top + 22,
                10,
                "NumB",
                align="right",
            )
            if home:
                self.link(self.x, top, self.r, top + 33, row["start"])
        self.rule(self.x, self.r, y + 9 + 4 * 34, 0.72)

    def cover(self):
        self.begin(1)
        self.rule(self.x, self.r, 78, 0.14, 1.15)
        self.text(
            "计算机学科专业基础  /  考研真题分专题练习", self.x, 105, 11, "BookB", DARK
        )
        self.text("408 大观", self.x - 1, 236, 63, "BookB")
        self.text("A4 纸笔做题本", self.x, 296, 32, "BookB")
        self.text("2009–2026 年真题   +   2027 年回忆版", self.x, 350, 15)
        self.text("四科 · 46 个专题 · 893 道题 · 无答案", self.x, 382, 12, g=DARK)
        self.subject_table(512, True)
        for x, lab, pg in [
            (self.x, "专题目录", 2),
            (self.x + 113, "打印与使用", 4),
            (self.x + 240, "按年找题", self.total - 3),
        ]:
            self.text(lab, x, 722, 10, "BookB", DARK)
            self.link(x, 706, x + 82, 727, pg, 0)
        self.footer()
        self.end()

    def contents(self, page, slice_):
        self.begin(page)
        self.prelim_header(
            "专题目录", "按科目与考点顺序编排。电子版可点击科目或专题跳转。"
        )
        y = 146
        for k, bs in groupby(self.source.boards[slice_], key=lambda b: b["subject"]):
            a = list(bs)
            self.rect(self.x, y, WIDTH, 23, PALE)
            self.text(k, self.x + 8, y + 15.5, 11, "BookB")
            self.text("题数", self.r - 74, y + 15, 8.5, "BookB", SECOND, "right")
            self.text("起始页", self.r - 8, y + 15, 8.5, "BookB", SECOND, "right")
            self.link(self.x, y, self.r, y + 23, self.catalog_map[a[0]["idx"]])
            y += 25
            for b in a:
                idx = b["idx"]
                p = self.catalog_map[idx]
                self.text(f"{idx:02d}", self.x + 8, y + 14.5, 10, "Num", SECOND)
                self.text(b["name"], self.x + 41, y + 14.7, 10.7)
                self.text(
                    str(b["count"]), self.r - 74, y + 14.5, 9.6, "Num", SECOND, "right"
                )
                self.text(number(p), self.r - 8, y + 14.5, 10, "NumB", INK, "right")
                self.link(self.x, y, self.r, y + 21.5, p)
                self.rule(self.x, self.r, y + 22, 0.83, 0.35)
                y += 22.4
            y += 9
        assert y < 788
        self.footer()
        self.end()

    def guide(self):
        self.begin(4)
        self.prelim_header("打印与使用", "标准 A4 直式 · 双面装订 · 按专题做题")
        items = [
            (
                "打印设置",
                [
                    "纸张选 A4，缩放选 100% 或「实际大小」，可选黑白或灰度。",
                    "双面请选择「沿长边翻转」。每张纸内侧的装订边留了 20 mm。",
                    "分科打印时按下表输入页码范围，顺序与原书一致。",
                ],
            ),
            (
                "动笔做题",
                [
                    "选择题右侧的方框可填写 A、B、C 或 D，下方留白可演算。",
                    "综合题设有作答区。左右对页可以摊开读题和作答。",
                    "标有「续」的题请接着读右页，图表和代码按原组保留。",
                ],
            ),
            (
                "查找原题",
                [
                    "页眉显示科目和专题，题签保留招生年份、原题号、分值和考点。",
                    "2027 年题签标注「回忆版」。题号索引列出各题的起始页。",
                ],
            ),
        ]
        y = 150
        for name, lines in items:
            self.rule(self.x, self.r, y, 0.59, 0.55)
            self.text(name, self.x, y + 22, 13, "BookB")
            for i, line in enumerate(lines):
                self.text(line, self.x, y + 46 + i * 22, 10.65)
            y += 61 + 22 * len(lines)
        self.subject_table(537, True)
        self.text("按年找题", self.x, 736, 10.5, "BookB")
        self.text(
            "从第 " + number(self.total - 3) + " 页起", self.x + 96, 736, 10, g=DARK
        )
        self.link(self.x, 722, self.x + 193, 742, self.total - 3, 0)
        self.footer()
        self.end()

    def header(self, q):
        chapter = f"专题 {q['idx']:02d}   {q['name']}"
        self.text(q["subject"], self.x, 40, 11, "BookB")
        self.text(chapter, self.r, 40, 10.15, "Book", DARK, "right")
        self.rule(self.x, self.r, 53, 0.36, 0.75)

    def tag(self, q, y, kind="question"):
        x, r = self.x, self.r
        is_mc = not q["app"]
        lab = label(q)
        if q["year"] == 2027:
            lab += "（回忆版）"
        if kind == "question":
            self.text(lab, x, y + 8, 10.35, "BookB")
            lx = x + pdfmetrics.stringWidth(lab, "BookB", 10.35) + 13
            limit = r - (110 if is_mc else 69)
            self.text(q["g"], lx, y + 8, 8.6, "Book", SECOND, fit=limit - lx)
            if is_mc:
                self.text(
                    f"{q['points']} 分", r - 64, y + 8, 9.15, "Book", DARK, "right"
                )
                self.text("选项", r - 50, y + 8, 8.2, "Book", SECOND)
                self.rect(r - 17, y - 4, 17, 17, None, 0.27, 0.85)
            else:
                self.text(
                    f"综合题  ·  {q['points']} 分", r, y + 8, 8.9, "Book", DARK, "right"
                )
        else:
            text = "续" if kind == "continuation" else "作答"
            self.text(f"{lab}  {text}", x, y + 8, 10.35, "BookB")
            suffix = "题面由左页继续" if kind == "continuation" else "题面见左页"
            self.text(suffix, r, y + 8, 9, "Book", DARK, "right")
        self.rule(x, r, y + 17.5, 0.73, 0.43)

    def art(self, q, y, part):
        a, b, c, d = q["clip"]
        if part == "first":
            d = q["split"]
        if part == "last":
            b = q["split"]
        sc = q["scale"]
        width = (c - a) * sc
        start = self.x + (WIDTH - width) / 2
        dest = [start, y, start + width, y + (d - b) * sc]
        self.layers.append(
            dict(
                page=self.n,
                serial=q["serial"],
                key=q["src"],
                idx=q["ix"],
                part=part,
                src=[a, b, c, d],
                dest=dest,
                scale=sc,
            )
        )
        return dest[3]

    def work(self, y, end, tip="作答区"):
        if end - y < 17:
            return
        self.text(tip, self.x, y + 13, 8.4, "Book", SECOND)
        off = 37 if len(tip) <= 3 else 54
        self.rule(self.x + off, self.r, y + 10.2, 0.76, 0.42)
        for k in range(1, int((end - y - 11) // 22) + 1):
            self.tick(self.x, y + 11 + k * 22)

    def mc_scratch(self, y, end, one):
        if one and end - y > 220:
            self.work(y + 6, end, "演算区")
        elif end - y > 85:
            for k in range(1, int((end - y) // 25) + 1):
                self.tick(self.x, y + k * 25)

    def question(self, q, y, space, last=False, one=False):
        self.tag(q, y)
        end = self.art(q, y + QHEAD, "full")
        target = end + space + (18 if q["app"] else 0)
        if q["app"]:
            self.work(end + 2, target)
        else:
            self.mc_scratch(end, target, one)
        if not last:
            self.rule(self.x, self.r, target + 7.5, 0.54, 0.48)
        assert target <= BOT + 0.01, (q["id"], target)

    def body(self, page, kind, entry):
        self.begin(page)
        if kind == "std":
            q = self.source.q[entry[0][0] - 1]
            self.header(q)
            for i, (serial, y, space) in enumerate(entry):
                self.question(
                    self.source.q[serial - 1],
                    y,
                    space,
                    i == len(entry) - 1,
                    len(entry) == 1,
                )
        elif kind == "note":
            q = self.source.q[entry - 1]
            self.header(q)
            self.text("演算与笔记", self.x, 90, 12, "BookB")
            for y in range(115, 779, 23):
                self.rule(self.x, self.r, y, 0.78, 0.42)
        else:
            serial, y, extras = entry
            q = self.source.q[serial - 1]
            self.header(q)
            if kind == "left":
                for num, pos, space in extras:
                    self.question(self.source.q[num - 1], pos, space)
                self.tag(q, y)
                end = self.art(q, y + QHEAD, "first" if q["split"] else "full")
                if q["split"]:
                    self.text(
                        "本题题干及续作区见右页 →",
                        self.r,
                        end + 21,
                        9.2,
                        "BookB",
                        DARK,
                        "right",
                    )
                    self.link(self.r - 153, end + 6, self.r, end + 26, page + 1)
                    self.work(end + 33, BOT, "作答区")
                else:
                    if BOT - end >= 90:
                        self.work(end + 3, BOT - 22, "草稿区")
                    self.text(
                        "作答区见右页 →", self.r, 789, 9.2, "BookB", DARK, "right"
                    )
                    self.link(self.r - 94, 777, self.r, 793, page + 1)
            else:
                self.tag(q, TOP, "continuation" if q["split"] else "response")
                self.link(self.r - 90, TOP - 5, self.r, TOP + 15, page - 1, q["y"])
                end = (
                    self.art(q, TOP + QHEAD, "last") if q["split"] else TOP + QHEAD - 5
                )
                self.work(end + 2, y)
                if extras:
                    self.rule(self.x, self.r, y + 8, 0.54, 0.48)
                for i, (num, pos, space) in enumerate(extras):
                    self.question(
                        self.source.q[num - 1], pos, space, i == len(extras) - 1
                    )
        self.footer()
        self.end()

    def year_index(self, pn, years):
        self.begin(pn)
        self.prelim_header(
            "按年找题", "按招生年份和原题号查找起始页。页码与 PDF 页序一致。"
        )
        x0 = self.x + 52
        dx = (WIDTH - 52) / 5
        y0 = 163
        dy = 12.55
        self.rect(self.x, 139, WIDTH, 24, PALE)
        self.text("题号", self.x + 19, 154, 8.75, "BookB")
        for i, year in enumerate(years):
            x = x0 + (i + 0.5) * dx
            self.text(
                str(year) + (" 回忆版" if year == 2027 else ""),
                x,
                154,
                9.6,
                "BookB",
                INK,
                "center",
            )
        for n in range(1, 48):
            y = y0 + (n - 1) * dy
            if n in (1, 11, 21, 31, 41):
                self.rule(self.x, self.r, y, 0.52, 0.58)
            elif n % 2 == 0:
                self.rect(self.x, y, WIDTH, dy, TINT)
            self.text(f"{n:02d}", self.x + 25, y + 9.2, 8.7, "NumB", DARK, "center")
            for i, year in enumerate(years):
                x = x0 + i * dx
                q = self.source.byid[f"{year}-{n:02}"]
                self.link(x, y, x + dx, y + dy, q["page"], q["y"])
                self.text(
                    number(q["page"]), x + dx / 2, y + 9.2, 9.1, "Num", INK, "center"
                )
        end = y0 + 47 * dy
        self.rule(self.x, self.r, end, 0.52, 0.58)
        if 2027 in years:
            self.text("2027 年共 47 题，均标为回忆版。", self.x, end + 19, 8.7, g=DARK)
        self.footer()
        self.end()

    def render(self):
        self.cover()
        self.contents(2, slice(0, 25))
        self.contents(3, slice(25, 46))
        self.guide()
        for n, (kind, entry) in enumerate(self.items, FRONT + 1):
            self.body(n, kind, entry)
        for i, year in enumerate(range(2009, 2028, 5)):
            self.year_index(self.total - 3 + i, range(year, min(year + 5, 2028)))
        toc = [
            [1, "封面", 1],
            [1, "专题目录", 2],
            [2, "数据结构、计算机组成原理", 2],
            [2, "操作系统、计算机网络", 3],
            [1, "打印与使用", 4],
        ]
        for row in self.subject_info:
            toc.append([1, row["name"], row["start"]])
            for br in self.source.boards[row["first"] - 1 : row["last"]]:
                first = next(q for q in self.source.q if q["idx"] == br["idx"])
                toc.append(
                    [
                        2,
                        f"{br['idx']:02d}  {br['name']}",
                        self.catalog_map[br["idx"]],
                        dict(kind=f.LINK_GOTO, to=f.Point(0, first["y"] - 30)),
                    ]
                )
        toc.append([1, "按年找题", self.total - 3])
        for i, year in enumerate(range(2009, 2028, 5)):
            toc.append([2, f"{year}–{min(year + 4, 2027)} 年", self.total - 3 + i])
        self.save(toc, DRAFT, PREP)

    def save(self, toc, destination, layout, **options):
        self.c.save()
        doc = f.open(stream=self.memory.getvalue(), filetype="pdf")
        assert len(doc) == self.total
        for lay in self.layers:
            p = doc[lay["page"] - 1]
            src = self.source.docs[lay["key"]]
            p.show_pdf_page(
                f.Rect(lay["dest"]), src, lay["idx"], clip=f.Rect(lay["src"])
            )
        for link in self.fields:
            p = doc[link["page"] - 1]
            p.insert_link(
                dict(
                    kind=f.LINK_GOTO,
                    page=link["to"] - 1,
                    to=f.Point(0, max(0, link["y"] - 35)),
                    **{"from": f.Rect(link["box"])},
                )
            )
        doc.set_toc(toc, collapse=1)
        catalog = doc.pdf_catalog()
        doc.xref_set_key(catalog, "PageLayout", "/TwoPageRight")
        doc.xref_set_key(catalog, "Lang", "(zh-CN)")
        doc.save(destination, garbage=4, deflate=True, use_objstms=1)
        dump(
            layout,
            dict(
                q=self.source.q,
                pages=self.items,
                subjects=self.subject_info,
                layers=self.layers,
                fields=self.fields,
                total=self.total,
                toc=[row[:3] for row in toc],
                **options,
            ),
        )
        print(
            "Built",
            destination,
            self.total,
            "pages",
            len(self.layers),
            "placements",
            len(self.fields),
            "links",
            destination.stat().st_size,
            "bytes",
        )


if __name__ == "__main__":
    source = Source()
    pages, subjects = plan(source)
    Book(source, pages, subjects).render()
