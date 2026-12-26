import csv
import json
from functools import lru_cache
from itertools import groupby
from pathlib import Path

import pymupdf as f
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

HOME = Path(__file__).resolve().parents[1]
BASE = HOME / "tmp"
TMP = BASE / "workbook"
OUT = HOME / "output/pdf"
TMP.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
FILE = OUT / "408大观·A4纸笔做题本.pdf"
W, H = A4
INNER, OUTER = 20 * mm, 16 * mm
WIDTH = W - INNER - OUTER
TOP, BOT = 75.0, 778.0
AREA = BOT - TOP
QHEAD = 27.0
FRONT = 4
read = lambda p: json.loads(p.read_text("utf-8-sig"))


def dump(path, x):
    path.write_text(json.dumps(x, ensure_ascii=False, indent=1), "utf8")


def bounds(p):
    r = f.Rect(126, 9.5, 614, p.rect.height - 9.5)
    for op, b in p.get_bboxlog():
        if min(b) < -10000 or max(b) > 10000:
            continue
        if op in ("fill-text", "stroke-text", "fill-image", "fill-path", "stroke-path"):
            r |= f.Rect(b) + (-1, -1, 1, 1)
    assert p.rect.contains(r) and r.width < 500, (p.number, r)
    return r


class Source:
    def __init__(self):
        self.docs = {}
        bank = BASE
        self.data = read(bank / "all.json")
        self.boards = read(BASE / "boards-q.json")
        self.path = {"cards": bank / "cardsq.pdf", "recall": bank / "recallq.pdf"}
        for k, v in self.path.items():
            self.docs[k] = f.open(v)
        assert len(self.docs["cards"]) == 846 and len(self.docs["recall"]) == 47
        assert len(self.boards) == 46 and len(self.data) == 893
        rows = list(
            csv.DictReader(
                (HOME / "output/408大观·逐题索引.csv").open(encoding="utf-8-sig")
            )
        )
        rows.sort(key=lambda r: int(r["逐题版PDF页"]))
        order = read(BASE / "single-q.json")
        assert len(order) == len(rows) == len(self.data)
        self.q = []
        for i, (card, r) in enumerate(zip(order, rows)):
            y, n = int(r["招生年份"]), int(r["原题号"])
            seq = (y - 2009) * 47 + n - 1
            meta = self.data[seq]
            board = self.boards[card["idx"] - 1]
            assert card["id"] == meta["id"] == f"{y}-{n:02}" and card[
                "page"
            ] == i + 1 == int(r["逐题版PDF页"])
            assert card["idx"] == int(r["专题编号"]) and board["name"] == r["专题名称"]
            assert (
                card["group"] == r["考点分组"]
                and board["subject"] == r["科目"] == meta["subject"]
            )
            assert int(r["分值"]) == meta["points"]
            key, ix = ("recall", n - 1) if y == 2027 else ("cards", seq)
            p = self.docs[key][ix]
            clip = bounds(p)
            scale = WIDTH / clip.width
            if meta["id"] in [
                "2012-44",
                "2012-47",
                "2025-44",
                "2026-44",
                "2017-45",
                "2024-47",
                "2023-44",
                "2019-45",
            ]:
                scale = min(scale, (AREA - QHEAD - 7) / clip.height)
            q = {
                k: meta[k]
                for k in ("id", "year", "n", "points", "subject", "old", "shared")
            }
            q.update(
                serial=i + 1,
                idx=card["idx"],
                name=board["name"],
                g=card["group"],
                app=n > 40,
                src=key,
                ix=ix,
                clip=list(clip),
                scale=scale,
                h=scale * clip.height,
            )
            q.update(work=need(q), split=None)
            if q["id"] in ("2015-44", "2024-44"):
                marker = "题43 中描述的计算机" if y == 2015 else "对于题43 中的计算机"
                ky = next(
                    b[1]
                    for b in p.get_text("blocks")
                    if marker.replace(" ", "") in b[4].replace(" ", "")
                )
                ink = [
                    b
                    for op, b in p.get_bboxlog()
                    if -1 < b[1] < p.rect.height and b[3] < p.rect.height + 1
                ]
                before = max(b[3] for b in ink if b[3] < ky - 1.6)
                after = min(b[1] for b in ink if b[1] > ky - 3)
                cut = (before + after) / 2
                assert after - before > 2.2 and all(not b[1] < cut < b[3] for b in ink)
                q["split"] = cut
            self.q.append(q)
        self.byid = {q["id"]: q for q in self.q}
        assert set(self.byid) == {
            f"{y}-{n:02}" for y in range(2009, 2028) for n in range(1, 48)
        }
        assert [(q["id"], q["g"]) for q in self.q] == [
            (c["id"], c["g"]) for b in self.boards for c in b["cards"]
        ]
        assert all(
            sum(q["points"] for q in self.q if q["year"] == y) == 150
            for y in range(2009, 2028)
        )


def need(q):
    # Minimum clear working height after the question, excluding label and separators.
    if not q["app"]:
        return 33 + min(27, max(0, q["h"] - 65) * 0.24)
    if q["idx"] == 2 or q["id"] in (
        "2014-41",
        "2016-43",
        "2017-41",
        "2021-41",
        "2022-41",
        "2023-41",
        "2024-41",
        "2026-41",
    ):
        return 395
    if q["id"] == "2021-45":
        return 245
    if q["idx"] == 30:
        return 335
    if q["points"] >= 13:
        return 287
    if q["points"] >= 10:
        return 254
    return 229


def placeable(qs):
    if len(qs) > 5 or len({q["idx"] for q in qs}) > 1:
        return
    apps = [q for q in qs if q["app"]]
    if len(apps) > 1 or (apps and len(qs) > 2):
        return
    required = [QHEAD + q["h"] + q["work"] + (18 if q["app"] else 0) for q in qs]
    sep = 15.0
    free = AREA - sum(required) - sep * (len(qs) - 1)
    if free < 0:
        return
    if not apps:
        # Leave simple problems relatively compact and give calculations more scratch space.
        weights = [max(1, min(2, q["h"] / 83)) for q in qs]
        scores = [q["work"] + free * w / sum(weights) for q, w in zip(qs, weights)]
        cost = 1.0 + sum(
            0.000016 * (min(250, w) - 74) ** 2 + 0.000008 * max(0, w - 220) ** 2
            for w in scores
        )
        if len(qs) == 1:
            cost += 1.10
    elif len(qs) == 1:
        scores = [qs[0]["work"] + free]
        cost = 1.0
    else:
        scores = [q["work"] + free * (0.82 if q["app"] else 0.18) for q in qs]
        if min(s for q, s in zip(qs, scores) if q["app"]) < 260:
            return
        cost = 1.19
    y = TOP
    row = []
    for q, v in zip(qs, scores):
        row.append((q["serial"], y, v))
        y += QHEAD + q["h"] + v + (18 if q["app"] else 0) + sep
    assert abs(y - sep - BOT) < 0.01
    return cost, row


def face(a, before, after):
    q = a[before]
    if len({x["idx"] for x in a}) > 1 or not q["app"] or (before and a[0]["app"]):
        return
    if after and any(x["app"] for x in a[-after:]) and (after > 1 or a[-1]["h"] > 220):
        return
    if q["split"] and (before or after):
        return
    if q["h"] < 210 and (before + after) == 0:
        return
    y = TOP
    extra = 0
    left = []
    right = []
    if before:
        m = a[0]
        v = m["work"] + 12
        left.append((m["serial"], TOP, v))
        y += QHEAD + m["h"] + v + 16
        if y + QHEAD + q["h"] > BOT - 5:
            return
        extra += 0.19
    end = BOT
    if after:
        for m in reversed(a[-after:]):
            v = m["work"] + (5 if after > 1 else 21)
            if m["id"] == "2026-37":
                v = m["work"]
            pos = end - QHEAD - m["h"] - v - (18 if m["app"] else 0)
            right.insert(0, (m["serial"], pos, v))
            end = pos - 16
        if end - TOP - QHEAD - 8 < max(q["work"], 262) and (
            end - TOP - QHEAD - 8 < 144
            or (end - TOP - QHEAD - 8) + (BOT - y - QHEAD - q["h"] - 18)
            < q["work"] + 22
        ):
            return
        extra += 0.2 * after + (0.12 if a[-1]["app"] else 0)
    if q["h"] < 365:
        extra += 0.45
    return 2.0 + extra, [
        ("left", (q["serial"], y, left)),
        ("right", (q["serial"], end, right)),
    ]


def solve(qs):
    @lru_cache(None)
    def dp(i, odd):
        if i == len(qs):
            return (0, []) if odd else (1.21, [("note", qs[-1]["serial"])])
        candidates = []
        for n in range(1, min(5, len(qs) - i) + 1):
            a = qs[i : i + n]
            part = placeable(a)
            if part:
                cost, row = part
                if (
                    i + n < len(qs)
                    and qs[i + n]["idx"] == a[-1]["idx"]
                    and qs[i + n]["g"] == a[-1]["g"]
                ):
                    cost += 0.085
                tail, items = dp(i + n, not odd)
                candidates.append((cost + tail, [("std", row)] + items))
        for before in [0, 1]:
            for after in [0, 1, 2]:
                n = before + after + 1
                if i + n > len(qs):
                    continue
                spread = face(qs[i : i + n], before, after)
                if not spread:
                    continue
                cost, both = spread
                tail, items = dp(i + n, False)
                blanks = (
                    [("note", qs[i - 1]["serial"] if i else qs[i]["serial"])]
                    if odd
                    else []
                )
                candidates.append((tail + cost + 5 * odd, blanks + both + items))
        if not candidates:
            return 1e6, []
        return min(candidates, key=lambda c: c[0])

    return dp(0, True)[1]


def plan(s):
    result = []
    subjects = []
    for k, group in groupby(s.q, key=lambda q: q["subject"]):
        a = list(group)
        pages = solve(a)
        start = FRONT + len(result) + 1
        subjects.append(
            dict(
                name=k,
                start=start,
                end=start + len(pages) - 1,
                count=len(a),
                mc=sum(not q["app"] for q in a),
                ap=sum(q["app"] for q in a),
                first=a[0]["idx"],
                last=a[-1]["idx"],
            )
        )
        assert len(pages) % 2 == 0
        result += pages
    for pn, (ty, entry) in enumerate(result, FRONT + 1):
        if ty == "note":
            continue
        if ty in ("left", "right"):
            q = s.q[entry[0] - 1]
            assert pn % 2 == (ty == "right")
            if ty == "left":
                q.update(page=pn, end=pn + 1, y=entry[1])
            for num, y, work in entry[2]:
                s.q[num - 1].update(page=pn, end=pn, y=y, space=work)
        else:
            for num, y, work in entry:
                s.q[num - 1].update(page=pn, end=pn, y=y, space=work)
    print("各科正文页码", [(c["name"], c["start"], c["end"]) for c in subjects])
    return result, subjects


if __name__ == "__main__":
    s = Source()
    r, c = plan(s)
    dump(TMP / "plan.json", dict(q=s.q, pages=r, subjects=c))
