"""只读检查。仅使用标准库，不下载、执行第三方题稿和分类脚本。"""

import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def check_notes():
    for folder, last, numbers in [
        ("notes", 2027, range(1, 41)),
        ("notes-app", 2026, range(41, 48)),
    ]:
        for year in range(2009, last + 1):
            path = ROOT / "src" / folder / f"{year}.txt"
            keys = []
            for i, line in enumerate(path.read_text("utf-8-sig").splitlines(), 1):
                if line.strip():
                    key, _, body = line.strip().partition(" ")
                    assert body.strip(), (path, i)
                    keys.append(key)
            assert sorted(keys) == [f"{year}-{n:02}" for n in numbers], path
    sol = (ROOT / "src/recall-solutions.typ").read_text("utf8")
    assert re.findall(r"(?m)^// (4[1-7])$", sol) == [str(n) for n in range(41, 48)]


def check_links():
    for path in [
        ROOT / "README.md",
        ROOT / "CONTRIBUTING.md",
        *(ROOT / "使用说明").glob("*.md"),
    ]:
        for url in re.findall(r"\]\(([^)]+)\)", path.read_text("utf8")):
            if not url.startswith(("https://", "http://", "#")):
                target = (path.parent / unquote(url.split("#")[0])).resolve()
                assert target.is_relative_to(ROOT) and target.exists(), (path, url)


def check_inputs():
    lock = json.loads((ROOT / "inputs.lock.json").read_text("utf8"))
    assert re.fullmatch("[a-f0-9]{40}", lock["official"])
    assert lock["recall"].startswith(
        "https://github.com/CHNragdoll/anki-pipeline/releases/download/"
    )
    for name, value in lock["sha256"].items():
        assert (
            name.startswith(("sources/official/", "tmp/packages/preview/"))
            or name == "sources/anki27.zip"
        )
        assert (
            ".." not in PurePosixPath(name).parts
            and "\\" not in name
            and ":" not in name
        )
        assert re.fullmatch("[a-f0-9]{64}", value)


if __name__ == "__main__":
    check_notes()
    check_links()
    check_inputs()
    print("简析、解答分段、文档内链与输入清单格式检查通过。")
