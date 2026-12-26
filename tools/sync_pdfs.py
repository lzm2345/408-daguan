"""将本地打包并通过校验的六册 PDF 与逐题索引同步到仓库。"""

import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "boards.pdf": "成品/01-408仿大观-专题大图-无答案版.pdf",
    "boards-answers.pdf": "成品/02-408仿大观-专题大图-有答案版.pdf",
    "reader.pdf": "成品/03-408仿大观-逐题版-无答案版.pdf",
    "reader-answers.pdf": "成品/04-408仿大观-逐题版-有答案版.pdf",
    "a4-workbook.pdf": "成品/05-408仿大观-A4做题本-纸笔版.pdf",
    "a4-compact.pdf": "成品/06-408仿大观-A4做题本-紧凑版.pdf",
    "index.csv": "使用说明/逐题索引.csv",
}


def main():
    folder = ROOT / "dist"
    checksums = {}
    for line in (folder / "SHA256SUMS.txt").read_text("utf-8-sig").splitlines():
        value, name = line.split(maxsplit=1)
        checksums[name] = value
    for name in FILES:
        with (folder / name).open("rb") as fp:
            digest = hashlib.file_digest(fp, "sha256").hexdigest()
        if digest != checksums.get(name):
            raise SystemExit(f"校验失败，未更新任何文件。请检查 {name}")
    for name, target in FILES.items():
        path = ROOT / target
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(folder / name, path)
        print(target)


if __name__ == "__main__":
    main()
