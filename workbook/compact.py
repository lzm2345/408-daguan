"""Print edition without writing areas. The question forms and metadata come from the paper edition."""

import collections
from itertools import groupby

import pymupdf as f
from build import DARK, INK, PALE, SECOND, TINT, Book, label, number
from plan import BOT, OUT, TMP, WIDTH, Source

FRONT = 2
INDEX = 2
Y0 = 72.0
TAG_H = 21.0
GAP = 12.0
SECTION_H = 22.0
PROOF = TMP / "compact"
DRAFT = OUT / "408大观·A4紧凑刷题版.pdf"
LAYOUT = PROOF / "layout.json"


def prepare(source):
    for q in source.q:
        clip = f.Rect(q["clip"])
        # With the shorter heading, use the full width unless the question exceeds the print area.
        scale = WIDTH / clip.width
        if q["id"] == "2015-44":
            # Keep the reference figures together and begin the next page at the subquestions.
            page = source.docs[q["src"]][q["ix"]]
            heading = next(
                b[1] for b in page.get_text("blocks") if "请回答下列问题" in b[4]
            )
            ink = [
                b
                for _, b in page.get_bboxlog()
                if -1 < b[1] < page.rect.height and b[3] < page.rect.height + 1
            ]
            above = max(b[3] for b in ink if b[3] < heading - 1.2)
            below = min(b[1] for b in ink if b[1] > heading - 2)
            cut = (above + below) / 2
            assert below - above > 1.2 and all(not b[1] < cut < b[3] for b in ink)
            q["split"] = cut
            scale = min(scale, (BOT - Y0 - TAG_H - 18) / (cut - clip.y0))
            assert scale >= 0.90
        elif q["split"] is None:
            scale = min(scale, (BOT - Y0 - TAG_H - 1) / clip.height)
        q.update(h=clip.height * scale, scale=scale)


def segments(questions):
    pieces = []
    for q in questions:
        a, b, c, d = q["clip"]
        if q["split"] is None:
            pieces.append((q, "full", q["h"]))
        else:
            cut = q["split"]
            pieces.extend(
                [
                    (q, "first", (cut - b) * q["scale"]),
                    (q, "last", (d - cut) * q["scale"]),
                ]
            )
    return pieces


def pack(questions, start):
    pieces = segments(questions)
    size = len(pieces)
    # Solve backward for both page parities. Page count takes priority.
    best = {(size, 0): (0, 0.0, None), (size, 1): (0, 0.0, None)}
    for i in range(size - 1, -1, -1):
        for parity in (0, 1):
            y = Y0
            rows = []
            prev = None
            options = []
            for j in range(i, size):
                q, part, height = pieces[j]
                if part == "last" and j > i:
                    break
                section = prev is not None and prev != q["idx"]
                if section:
                    y += SECTION_H
                bottom = y + TAG_H + height
                if bottom > BOT + 0.001:
                    break
                rows.append([q["serial"], part, y, bottom, section])
                next_count, next_cost, _ = best[j + 1, 1 - parity]
                unused = (BOT - bottom) / (BOT - Y0)
                # Prefer even/odd spreads for the two split questions when it costs no page.
                cost = unused**3 * (0.25 if j == size - 1 else 1)
                if part == "first" and parity == 1:
                    cost += 0.68
                if j + 1 < size and part != "first":
                    following = pieces[j + 1][0]
                    if q["idx"] == following["idx"] and q["g"] == following["g"]:
                        cost += 0.018
                options.append((1 + next_count, cost + next_cost, (j + 1, rows.copy())))
                if part == "first":
                    break
                y = bottom + GAP
                prev = q["idx"]
            assert options, (i, pieces[i])
            best[i, parity] = min(options, key=lambda option: option[:2])
    pages = []
    i = 0
    parity = start % 2
    while i < size:
        i, rows = best[i, parity][2]
        pages.append(rows)
        parity = 1 - parity
    return pages


def paginate(source):
    prepare(source)
    body = []
    info = []
    for subject, group in groupby(source.q, key=lambda q: q["subject"]):
        questions = list(group)
        start = FRONT + len(body) + 1
        batch = pack(questions, start)
        for page, rows in enumerate(batch, start):
            for serial, part, y, bottom, section in rows:
                q = source.q[serial - 1]
                if part in ("full", "first"):
                    q.update(page=page, y=y)
                if part in ("full", "last"):
                    q.update(end=page)
        info.append(
            dict(
                name=subject,
                start=start,
                end=start + len(batch) - 1,
                count=len(questions),
                mc=sum(not q["app"] for q in questions),
                ap=sum(q["app"] for q in questions),
                first=questions[0]["idx"],
                last=questions[-1]["idx"],
            )
        )
        body.extend(batch)
    assert all(q["page"] <= q["end"] <= q["page"] + 1 for q in source.q)
    return body, info


class CompactBook(Book):
    edition = "紧凑刷题版"

    def __init__(self, source, body, info):
        super().__init__(source, body, info)
        self.total = FRONT + len(body) + INDEX
        self.c.setTitle("408 大观｜A4 紧凑刷题版")

    def cover(self):
        self.begin(1)
        self.rule(self.x, self.r, 63, 0.14, 1.15)
        self.text(
            "计算机学科专业基础  /  考研真题分专题练习", self.x, 87, 11, "BookB", DARK
        )
        self.text("408 大观", self.x - 1, 190, 63, "BookB")
        self.text("A4 紧凑刷题版", self.x, 246, 32, "BookB")
        self.text("2009–2026 年真题   +   2027 年回忆版", self.x, 299, 15)
        self.text("四科 · 46 个专题 · 893 道题 · 无答案", self.x, 328, 12, g=DARK)
        self.subject_table(394, True)
        self.text("打印设置", self.x, 575, 12, "BookB")
        self.text(
            "A4 · 实际大小（100%）· 双面沿长边翻转 · 内侧装订边 20 mm",
            self.x,
            601,
            10.5,
            g=DARK,
        )
        self.text(
            "按上表页码范围分科打印。题目连续排印，可另用草稿纸作答。",
            self.x,
            622,
            10.5,
            g=DARK,
        )
        self.rule(self.x, self.r, 652, 0.77)
        for x, lab, p in [
            (self.x, "专题目录", 2),
            (self.x + 129, "按年找题", self.total - 1),
        ]:
            self.text(lab, x, 677, 11, "BookB")
            self.link(x, 660, x + 103, 682, p, 0)
        self.footer()
        self.end()

    def contents(self):
        self.begin(2)
        self.prelim_header(
            "专题目录", "按原版考点顺序编排。电子版可点击科目或专题跳转。"
        )
        columns = (self.source.boards[:25], self.source.boards[25:])
        width = (WIDTH - 23) / 2
        for side, boards in enumerate(columns):
            x = self.x + side * (width + 23)
            r = x + width
            y = 146
            for subject, items in groupby(boards, key=lambda b: b["subject"]):
                items = list(items)
                self.rect(x, y, width, 22, PALE)
                self.text(subject, x + 7, y + 15, 10, "BookB")
                self.text("起始页", r - 7, y + 15, 8.2, "BookB", SECOND, "right")
                self.link(x, y, r, y + 22, self.catalog_map[items[0]["idx"]])
                y += 24
                for b in items:
                    idx = b["idx"]
                    first = next(q for q in self.source.q if q["idx"] == idx)
                    self.text(f"{idx:02d}", x + 7, y + 14, 9.4, "NumB", SECOND)
                    self.text(b["name"], x + 32, y + 14, 9.75, fit=width - 70)
                    self.text(
                        number(first["page"]), r - 7, y + 14, 9.6, "NumB", align="right"
                    )
                    self.link(x, y, r, y + 21, first["page"], first["y"])
                    self.rule(x, r, y + 21.5, 0.83, 0.4)
                    y += 22.2
                y += 11
        self.footer()
        self.end()

    def compact_tag(self, q, y, part):
        text = label(q)
        if q["year"] == 2027:
            text += "（回忆版）"
        if part == "last":
            text += "  续"
        self.text(text, self.x, y + 8, 10.35, "BookB")
        width = self.c.stringWidth(text, "BookB", 10.35)
        gx = self.x + width + 12
        self.text(q["g"], gx, y + 8, 8.65, "Book", SECOND, fit=self.r - gx - 95)
        caption = "综合题" if q["app"] else "选择题"
        self.text(
            f"{caption}  ·  {q['points']} 分", self.r, y + 8, 8.9, "Book", DARK, "right"
        )

    def body(self, pn, entries):
        self.begin(pn)
        self.header(self.source.q[entries[0][0] - 1])
        for i, (serial, part, y, bottom, section) in enumerate(entries):
            q = self.source.q[serial - 1]
            if section:
                self.rect(self.x, y - SECTION_H + 1, WIDTH, 16, PALE)
                self.text(
                    f"专题 {q['idx']:02d}   {q['name']}",
                    self.x + 6,
                    y - SECTION_H + 12.5,
                    8.9,
                    "BookB",
                )
            self.compact_tag(q, y, part)
            end = self.art(q, y + TAG_H, part)
            assert abs(end - bottom) < 0.001
            if part == "first":
                self.text(
                    "本题续见下一页 →", self.r, end + 13, 9.2, "BookB", DARK, "right"
                )
                self.link(self.r - 111, end + 2, self.r, end + 17, pn + 1)
            elif part == "last":
                self.link(self.x, y - 4, self.x + 125, y + 13, pn - 1, q["y"])
            if i < len(entries) - 1 and not entries[i + 1][-1]:
                self.rule(self.x, self.r, end + 4.5, 0.73, 0.44)
        self.footer()
        self.end()

    def year_index(self, pn, years):
        self.begin(pn)
        self.prelim_header(
            "按年找题", "按招生年份和原题号查找起始页。页码与 PDF 页序一致。"
        )
        x0 = self.x + 43
        dx = (WIDTH - 43) / len(years)
        y0 = 162
        dy = 12.6
        self.rect(self.x, 139, WIDTH, 23, PALE)
        self.text("题号", self.x + 19, 154, 8.65, "BookB")
        for i, year in enumerate(years):
            x = x0 + (i + 0.5) * dx
            self.text(
                str(year) + (" *" if year == 2027 else ""),
                x,
                154,
                9.5,
                "NumB",
                INK,
                "center",
            )
        for n in range(1, 48):
            y = y0 + (n - 1) * dy
            if n in (1, 11, 21, 31, 41):
                self.rule(self.x, self.r, y, 0.53, 0.58)
            elif n % 2 == 0:
                self.rect(self.x, y, WIDTH, dy, TINT)
            self.text(f"{n:02d}", self.x + 27, y + 9.2, 8.65, "NumB", DARK, "center")
            for i, year in enumerate(years):
                x = x0 + i * dx
                q = self.source.byid[f"{year}-{n:02}"]
                self.link(x, y, x + dx, y + dy, q["page"], q["y"])
                self.text(
                    number(q["page"]), x + dx / 2, y + 9.2, 9.3, "Num", INK, "center"
                )
        end = y0 + 47 * dy
        self.rule(self.x, self.r, end, 0.53, 0.58)
        if 2027 in years:
            self.text("* 2027 年为回忆版。", self.x, end + 19, 8.75, g=DARK)
        self.footer()
        self.end()

    def render(self):
        self.cover()
        self.contents()
        for pn, entries in enumerate(self.items, FRONT + 1):
            self.body(pn, entries)
        self.year_index(self.total - 1, range(2009, 2019))
        self.year_index(self.total, range(2019, 2028))
        toc = [[1, "封面及打印设置", 1], [1, "专题目录", 2]]
        for row in self.subject_info:
            toc.append([1, row["name"], row["start"]])
            for board in self.source.boards[row["first"] - 1 : row["last"]]:
                q = next(q for q in self.source.q if q["idx"] == board["idx"])
                toc.append(
                    [
                        2,
                        f"{board['idx']:02d}  {board['name']}",
                        q["page"],
                        dict(kind=f.LINK_GOTO, to=f.Point(0, q["y"] - 29)),
                    ]
                )
        toc.extend(
            [
                [1, "按年找题", self.total - 1],
                [2, "2009–2018 年", self.total - 1],
                [2, "2019–2027 年", self.total],
            ]
        )
        self.save(
            toc, DRAFT, LAYOUT, compact=True, front=FRONT, tag_height=TAG_H, top=Y0
        )
        print(
            "Body pages",
            len(self.items),
            "question arrays",
            dict(collections.Counter(len(e) for e in self.items)),
        )
        print(
            "Subject page ranges",
            [(s["name"], s["start"], s["end"]) for s in self.subject_info],
        )
        print(
            "Split question pages",
            [(q["id"], q["page"], q["end"]) for q in self.source.q if q["split"]],
        )


if __name__ == "__main__":
    PROOF.mkdir(exist_ok=True)
    source = Source()
    body, info = paginate(source)
    CompactBook(source, body, info).render()
