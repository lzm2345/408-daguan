"""一专题一张自由画布。先按题意排出考点组，再组合各组，最后由排好的内容确定 PDF 纸张。"""

import math
from functools import lru_cache

CW, CH = 640.0, 60.0  # 所有专题等宽等字级，允许任意高度
INSET = 32.0
CONTENT_W = CW - INSET * 2
BODY_SCALE = CONTENT_W / 480.0
TOP = 20.0
ANSWER_GAP = 27.0
V = 58.0  # 同列卡片的净空
CG = 104.0  # 同一个考点内的栏距
PAD, GT, GB = 62.0, 130.0, 52.0  # 小组的边距
XG, YG = 128.0, 112.0  # 不同考点块之间的净空
OT, OP, OB = 162.0, 84.0, 84.0  # 总框内边距
TAB = 84.0


def bottom_pad(q, answer):
    if answer:
        return 28.0
    return 50.0 if q["n"] <= 40 else 108.0


def group_columns(items, k, H):
    """只在相邻年份之间断栏，兼顾列长和各列容量，保留短栏尾端的自然空白。"""
    heights = [H[q["id"]] + V for q in items]
    n = len(items)

    @lru_cache(None)
    def split(i, c):
        if c == 1:
            h = sum(heights[i:]) - V
            return h, h * h, (n,)
        choices = []
        acc = 0
        for j in range(i + 1, n - c + 2):
            acc += heights[j - 1]
            a = acc - V
            h, side, idx = split(j, c - 1)
            choices.append((max(a, h), side + a * a, (j,) + idx))
        return min(choices)

    height, _, idx = split(0, k)
    cols = [items[a:b] for a, b in zip((0,) + idx, idx)]
    return height, cols


def pack(board, heights):
    names = list(board["groups"])
    rows = list(board["groups"].values())
    n = len(rows)
    areas = [CW * sum(heights[t["id"]] for t in group) for group in rows]
    ink = sum(areas)
    # 每组的列宽、列数和高度只依赖题卡。禁止把短列拉满，避免把长题压到一条窄缝里。
    choices = []
    for i, questions in enumerate(rows):
        vals = []
        for k in range(1, min(len(questions), 6) + 1):
            height, cols = group_columns(questions, k, heights)
            w = k * CW + (k - 1) * CG + 2 * PAD
            h = height + GT + GB
            ratio = w / h
            fullest = max(len(col) for col in cols)
            if fullest > 5 and k < min(len(questions), 6):
                continue
            spread = abs(math.log(ratio / 1.22))
            covered = areas[i] / (CW * k * height)
            low = max(0, 0.58 - covered)
            penalty = (
                areas[i]
                / ink
                * (
                    0.31 * spread
                    + 0.48 * max(0, spread - 0.85) ** 2
                    + 1.9 * low
                    + 0.12 * max(0, fullest - 4)
                )
            )
            vals.append((w, h, penalty, [(i, 0.0, 0.0, w, h, cols)]))
        choices.append(vals)

    # 按连续的考点顺序组合相邻块。只在组与组之间换行，保留不同高度造成的台阶。
    @lru_cache(None)
    def plan(a, b):
        if b - a == 1:
            return choices[a]
        table = {}
        part = sum(areas[a:b])
        for cut in range(a + 1, b):
            for xh, xv, xp, xx in plan(a, cut):
                for yh, yv, yp, yy in plan(cut, b):
                    for horiz in (True, False):
                        if horiz:
                            w, h = xh + XG + yh, max(xv, yv)
                            dx, dy = xh + XG, 0.0
                        else:
                            w, h = max(xh, yh), xv + YG + yv
                            dx, dy = 0.0, xv + YG
                        r = w / h
                        rho = part / (w * h)
                        if max(w, h) > 10300:
                            continue
                        if r > 5 or r < 0.18:
                            continue
                        # 接合处允许留白，但避免两组高度极度悬殊且右侧悬空。
                        gap = 1 - (xh * xv + yh * yv) / (
                            w * h - (XG * h if horiz else YG * w)
                        )
                        pen = xp + yp + 0.46 * part / ink * max(0, gap - 0.27)
                        score = pen + part / ink * (
                            0.60 * abs(math.log(rho / 0.44))
                            + 0.045 * abs(math.log(r / 1.15))
                        )
                        key = round(7.5 * math.log(r))
                        if key not in table or score < table[key][0]:
                            joined = xx + [
                                (i, x + dx, y + dy, ww, hh, col)
                                for i, x, y, ww, hh, col in yy
                            ]
                            table[key] = (score, (w, h, pen, joined))
        return [v for _, v in table.values()]

    def rank(c):
        w, h, pen, items = c
        ratio = (w + 2 * OP) / (h + OT + OB)
        compact = ink / ((w - 2 * PAD) * (h - GT - GB))
        loss = abs(math.log(compact / 0.505))
        return (
            pen
            + 0.64 * loss
            + 0.36 * abs(math.log(ratio / 1.29))
            + 0.48 * max(0, ratio - 1.74)
            + 0.67 * max(0, 0.80 - ratio)
        )

    w, h, _, items = min(plan(0, n), key=rank)
    width, height = w + 2 * OP, h + OT + OB
    group_boxes = []
    cards = []
    for idx, x, y, gw, gh, cols in items:
        x += OP
        y += OT
        group_boxes.append((names[idx], x, y, gw, gh))
        for j, col in enumerate(cols):
            y1 = y + GT
            for q in col:
                ch = heights[q["id"]]
                cards.append((q, x + PAD + j * (CW + CG), y1, CW, ch))
                y1 += ch + V
    return width, height, group_boxes, cards


def canvas(w, h, cards):
    area = sum(ww * hh for _, x, y, ww, hh in cards)
    # 组块占据的范围决定纸张，不对正文或题卡做二次缩放。
    # 原版首张大图中，题卡面积中位约占整页的 24.45%。保留相近的外侧留白。
    inset = max(0.092, min(0.226, (math.sqrt(area / (w * h * 0.248)) - 1) / 2))
    pw = math.ceil(w * (1 + 2 * inset) / 4) * 4
    ph = math.ceil(h * (1 + 2 * inset) / 4) * 4
    return pw, ph, (pw - w) / 2, (ph - h) / 2
