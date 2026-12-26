"""从上游分类表及原卷导出逐题条目，题目、答案分别渲染。需用 -X utf8 运行。"""

import collections
import json
import re
import runpy
from pathlib import Path

from editorial import revise_answer, revise_question

root = Path("sources/official").resolve()
T = Path("tmp")
from inputs import verify_materials

verify_materials()
x = runpy.run_path(str(root / "scripts/extract-collection-answers.py"))
catalog = json.loads((root / "真题分类汇编/collections.json").read_text("utf8"))
classes = collections.defaultdict(list)
index = {}
for g in catalog:
    for row in g["rows"]:
        plan = x["PLANS"][row["title"]]
        index[row["code"]] = row
        for s, nums in plan["sections"].items():
            for y, n in nums:
                classes[y, n].append((row["code"], s))
assert len(classes) == 842
historical = {
    (2012, 18): ("coa-05-04", "微指令编码"),
    (2014, 18): ("coa-05-04", "微指令编码"),
    (2013, 20): ("coa-03-05", "磁盘阵列 RAID"),
    (2013, 37): ("cn-03-01", "HDLC 组帧"),
}
for k, v in historical.items():
    classes[k].append(v)
shared = {
    (2014, 43): (42,),
    (2014, 45): (44,),
    (2015, 44): (43,),
    **{(2016, n): (33,) for n in range(34, 42)},
    (2017, 44): (43,),
    (2017, 45): (43, 44),
    (2018, 45): (44,),
    (2019, 46): (45,),
    **{(y, 44): (43,) for y in range(2023, 2027)},
}


def background(y, n, qs):
    b = qs[n - 1]
    if (y, n) == (2016, 33):
        return b.split("// 题33～41共用图结束")[0].strip()
    head = b.split("#subquestions")[0]
    head = re.sub(r"^\s*（(?:本题)?\d+分）", "", head)
    head = re.sub(r"(?:请回答|根据题44图回答)[^\n]*", "", head).strip()
    if (y, n) == (2015, 43):
        draw = b[b.index("#align(center, cetz.canvas") :].split("\n+ 控制信号SRout")[0]
        head += "\n\n" + draw.rstrip()
    return (
        '#text(font: "Microsoft YaHei",size: 0.9em, fill: rgb("#485666"))[〔题%d 共用材料〕]\n'
        % n
        + head
    )


def rebase(s, y):
    return (
        s.replace('"../../assets/', '"/sources/official/assets/')
        .replace(
            '"official-images/',
            f'"/sources/official/历年真题+参考解答/{y}/official-images/',
        )
        .replace("FZShuSong-Z01S", "SimSun")
    )


def record(y, n, points, category, q, a, **kwargs):
    code, leaf = category
    row = index[code]
    return dict(
        id=f"{y}-{n:02}",
        year=y,
        n=n,
        points=points,
        subject=row["subject"],
        chapter=row["chapter"],
        topic=row["title"],
        section=leaf,
        code=code,
        old=(y, n) in historical,
        shared=shared.get((y, n), ()),
        extra=[c for c in classes[y, n] if c != category],
        q=q,
        a=a,
        **kwargs,
    )


def build(save=True):
    out = []
    for y in range(2009, 2027):
        ap, ans = x["answers"](root, y)
        qs = x["questions"](ap.with_name(str(y) + ".typ"))
        assert len(qs) == len(ans) == 47
        for n, q in enumerate(qs, 1):
            p = 2 if n <= 40 else int(re.search(r"（(?:本题)?(\d+)分）", q)[1])
            q = q.strip()
            if (y, n) == (2010, 46):
                q = (
                    q.replace("canvas(length: 1.2cm", "canvas(length: 2.05cm")
                    .replace("0.58,", "0.49,")
                    .replace("0.58)", "0.49)")
                    .replace("0.48,", "0.54,")
                    .replace("0.60)", "0.56)")
                    .replace("0.62)", "0.56)")
                )
            q = q.replace("如下页图", "如下图").replace(
                "页表部分内容如下页表所示", "页表部分内容如下表所示"
            )
            if (y, n) in {(2009, 47), (2010, 6), (2011, 21), (2011, 44), (2012, 45)}:
                q = re.sub(
                    r"(?<=[\u4e00-\u9fff])\s*\n\s*\n\s*(?=[\u4e00-\u9fff])", "", q
                )
            if (y, n) == (2022, 8):
                q = (
                    q.replace(
                        "((8+px,2.5),(x,0.5))", "((14+px*1.38,2.16),(x*1.75,0.44))"
                    )
                    .replace("content((8,2.5)", "content((14,2.9)")
                    .replace("content((x,0),", "content((x*1.75,0),")
                    .replace("std.rect(radius:", "std.rect(fill:white,radius:")
                )
            if (y, n) == (2021, 15):
                assert "按字节编址" in q
                q = q.replace("按字节编址", "按字编址")
            if (y, n) == (2012, 2):
                pre, post = q.split("#choices", 1)
                q = (
                    pre[: pre.index("$")]
                    + "$a + b - a ast ((c + d) \\/ e - f) + g$转换为等价的后缀表达式\n"
                    + pre[pre.index("$a b +") :]
                    + "#choices"
                    + post
                )
            if (y, n) in historical:
                assert q.startswith("#strike[") and q.endswith("]")
                q = q[len("#strike[") : -1].strip()
            if (y, n) in shared:
                bg = "\n\n".join(background(y, i, qs) for i in shared[y, n])
                q = bg + "\n\n" + q
            a = x["clean_answer"](ans[n], y, n)
            a = (
                a.replace("细则见下页表", "细则见下表")
                .replace("如下页图", "如下图")
                .replace("根据下页图中", "根据下图中")
            )
            if (y, n) in {(2012, 47), (2013, 47)}:
                a = re.sub(
                    r"(?<=[\u4e00-\u9fff])\s*\n\s*\n\s*(?=[\u4e00-\u9fff])", "", a
                )
            if (y, n) == (2014, 41):
                a = a.replace("weight域\n\n  的值", "weight 域的值")
            hdr = "【评分说明】合理给出部件名称或功能说明均给分。"
            if (y, n) == (2013, 44):
                a += "\n\n" + hdr
            if (y, n) == (2013, 45):
                assert a.startswith(hdr)
                a = a.removeprefix(hdr).strip().replace("③ ③ 对 empty", "③ 对 empty")
            if n <= 40:
                assert len(a) == 1 and a in "ABCD"
            chosen = classes[y, n][0]
            out.append(
                record(
                    y,
                    n,
                    p,
                    chosen,
                    rebase(revise_question(y, n, q), y),
                    rebase(revise_answer(y, n, a), y),
                )
            )
        total = sum(d["points"] for d in out if d["year"] == y)
        if save:
            print(y, len(qs), total)
        assert total == 150
    assert len(out) == 846
    if save:
        (T / "historical.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=1), "utf8"
        )
    return out


if __name__ == "__main__":
    build()
