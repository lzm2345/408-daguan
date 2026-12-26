import collections
import json
import re
from pathlib import Path

import pymupdf as f
import typst

T = Path("tmp")
root = Path.cwd()
styles = Path("src/style.typ")


def typeset_note(line):
    # 将简析末尾的一小段放在同一行，避免单字或单位被单独换行。
    tokens = list(re.finditer(r"[A-Za-z0-9_]+(?:[./×＋−][A-Za-z0-9_]+)*|[^\s]", line))

    def as_text(s):
        return "#text(" + json.dumps(s, ensure_ascii=False) + ")"

    split = max(0, len(tokens) - 5)
    # 句读随前面的字，运算符后面紧跟的式子也尽量放在一起。
    while split < len(tokens) - 2 and tokens[split].group() in "，、。；：！？）】》”":
        split += 1
    if split >= 2 and tokens[split - 1].group() in "×÷＋−+*/=":
        split -= 2
    start = tokens[split].start()
    return "#note[" + as_text(line[:start]) + "#box[" + as_text(line[start:]) + "]]"


def format_d(d, kind, notes):
    n = d["n"]
    if kind == "q":
        v = d["q"]
    elif n <= 40:
        ans = "C（大纲）　A（按印刷题面）" if d["id"] == "2012-17" else d["a"]
        v = '#answer-key-letter("' + ans + '")'
        if d["id"] in notes:
            v += "\n\n" + typeset_note(notes[d["id"]])
    else:
        v = '#text(font:"Microsoft YaHei",size:12pt,weight:"bold",fill:rgb("#dd4b1e"))[参考解答]'
        if d["id"] in notes:
            v += "\n\n" + typeset_note(notes[d["id"]])
        v += "\n\n#solution[\n" + d["a"] + "\n]"
    return "#card[\n" + v + "\n]"


def compile_file(name, entries):
    file = T / (name + ".typ")
    prefix = styles.read_text("utf8") + "\n#show: card-style\n"
    doc = prefix + "\n#pagebreak()\n".join(entries) + "\n"
    file.write_text(doc, "utf8")
    try:
        data, warnings = typst.compile_with_warnings(
            str(file.resolve()),
            root=str(root),
            package_path=str((T / "packages").resolve()),
            pdf_tags=False,
            timestamp=0,
        )
    except typst.TypstError as err:
        print(
            str(err), getattr(err, "diagnostic", None) or repr(err)[:1200], flush=True
        )
        raise
    (T / (name + ".pdf")).write_bytes(data)
    (T / (name + ".warnings")).write_text(
        "\n".join(str(getattr(x, "diagnostic", "") or x) for x in warnings), "utf8"
    )
    doc = f.open(stream=data, filetype="pdf")
    print(
        name,
        len(doc),
        "pages",
        len(data),
        "bytes",
        len(warnings),
        "warnings",
        collections.Counter([str(w)[:90] for w in warnings]).most_common(12),
        flush=True,
    )
    assert len(doc) == len(entries), (name, len(doc), len(entries))


def read_notes():
    notes = {}
    for folder, end, numbers in [
        ("notes", 2027, range(1, 41)),
        ("notes-app", 2026, range(41, 48)),
    ]:
        for year in range(2009, end + 1):
            file = Path("src", folder, f"{year}.txt")
            expected = {f"{year}-{n:02}" for n in numbers}
            for line_no, line in enumerate(file.read_text("utf-8-sig").splitlines(), 1):
                if not line.strip():
                    continue
                key, _, body = line.strip().partition(" ")
                if key not in expected or not body.strip():
                    raise ValueError(
                        f"{file} 第 {line_no} 行的题号重复、格式错误或正文为空。"
                    )
                expected.remove(key)
                notes[key] = body.strip()
            if expected:
                raise ValueError(f"{file} 缺少 {', '.join(sorted(expected))}")
    return notes


def solutions():
    text = Path("src/recall-solutions.typ").read_text("utf8")
    markers = re.findall(r"(?m)^// (4[1-7])\n", text)
    if markers != [str(n) for n in range(41, 48)]:
        raise ValueError("回忆版解答需要依次保留 // 41 到 // 47 这七个标题")
    sol = [s.strip() for s in re.split(r"(?m)^// 4[1-7]\n", text)[1:]]
    if not all(sol):
        raise ValueError("回忆版综合题缺少解答")
    return sol


def do():
    qs = json.loads((T / "historical.json").read_text("utf8"))
    notes = read_notes()
    new = json.loads((T / "recall.json").read_text("utf8"))
    for i, s in enumerate(solutions()):
        new[40 + i]["a"] = s
    compile_file("recalla", [format_d(d, "a", notes) for d in new])
    (T / "all.json").write_text(
        json.dumps(qs + new, ensure_ascii=False, indent=1), "utf8"
    )
    for kind in ("q", "a"):
        compile_file("cards" + kind, [format_d(d, kind, notes) for d in qs])


if __name__ == "__main__":
    do()
