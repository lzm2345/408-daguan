"""408 大观的命令行入口。所有输出均相对于本文件。"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
ASSETS = {
    "pdf/408大观·无答案版.pdf": "boards.pdf",
    "pdf/408大观·有答案版.pdf": "boards-answers.pdf",
    "逐题阅读/408大观·逐题阅读·无答案版.pdf": "reader.pdf",
    "逐题阅读/408大观·逐题阅读·有答案版.pdf": "reader-answers.pdf",
    "pdf/408大观·A4纸笔做题本.pdf": "a4-workbook.pdf",
    "pdf/408大观·A4紧凑刷题版.pdf": "a4-compact.pdf",
    "408大观·分专题原版式.zip": "topics.zip",
    "408大观·逐题索引.csv": "index.csv",
}
STATE = Path("tmp/build.json")


def digest(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def snapshot():
    paths = [Path("daguan.py"), Path("inputs.lock.json"), Path("requirements.txt")]
    for folder in ("src", "workbook"):
        paths.extend(
            p for p in Path(folder).rglob("*") if p.suffix in (".py", ".typ", ".txt")
        )
    paths.extend(Path("output", name) for name in ASSETS)
    return {path.as_posix(): digest(path) for path in paths}


def run(script, *args):
    print(f"\n→ {script} {' '.join(args)}", flush=True)
    subprocess.run([sys.executable, "-X", "utf8", script, *args], check=True)


def check_environment():
    from importlib.metadata import PackageNotFoundError, version

    errors = []
    for line in Path("requirements.txt").read_text("utf8").splitlines():
        package, expected = line.split("==")
        try:
            actual = version(package)
        except PackageNotFoundError:
            actual = "未安装"
        if actual != expected:
            errors.append(f"{package} 需要 {expected}，当前 {actual}")
    fonts = [
        "msyh.ttc",
        "msyhbd.ttc",
        "arial.ttf",
        "arialbd.ttf",
        "simsun.ttc",
        "times.ttf",
        "consola.ttf",
        "seguisym.ttf",
        "cambria.ttc",
    ]
    for font in fonts:
        if not Path("C:/Windows/Fonts", font).is_file():
            errors.append("缺少字体 " + font)
    if errors:
        raise SystemExit("\n".join(errors))
    from typeset import read_notes, solutions

    print(
        f"环境检查通过。读取 {len(read_notes())} 条简析和提示、{len(solutions())} 道回忆版综合题解答。"
    )


def build():
    STATE.write_text("{}", "utf8")
    for path in (
        "src/extract.py",
        "src/recall.py",
        "src/typeset.py",
        "src/publish.py",
        "workbook/build.py",
        "workbook/compact.py",
        "src/page_index.py",
    ):
        run(path)
    STATE.write_text(json.dumps(snapshot(), ensure_ascii=False, indent=2), "utf8")
    print("成品已写到 output/。运行 python daguan.py verify 检查版面。")


def verify():
    if not STATE.is_file() or json.loads(STATE.read_text("utf8")) != snapshot():
        raise SystemExit("编排源文件或成品有变化，请先运行 python daguan.py build")
    run("src/page_index.py", "--check")
    run("src/verify.py")
    run("src/reader_check.py")
    run("workbook/verify.py")
    run("workbook/verify.py", "compact")
    print("版面、索引和跳转检查通过。")


def package():
    verify()
    dest = Path("dist")
    dest.mkdir(exist_ok=True)
    hashes = []
    for src, name in ASSETS.items():
        target = dest / name
        shutil.copyfile(Path("output", src), target)
        hashes.append(f"{digest(target)}  {name}\n")
    (dest / "SHA256SUMS.txt").write_text("".join(hashes), "ascii", newline="\n")
    print("本地候选附件已写入 dist/。")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="cmd", required=True)
    prep = cmd.add_parser("prepare", help="下载并校验固定版本的输入资料")
    prep.add_argument(
        "--from",
        dest="local",
        type=Path,
        help="从已准备好的另一份工程读取输入文件，离线使用",
    )
    cmd.add_parser("check", help="检查字体、依赖和简析文件，无需下载题源")
    mini = cmd.add_parser("preview", help="单题预览，例如 preview 2011-01")
    mini.add_argument("id", help="招生年份-两位题号")
    cmd.add_parser("build", help="重建六册 PDF、分专题包和索引")
    cmd.add_parser("verify", help="校验上次构建的全部版面")
    cmd.add_parser("package", help="先校验，再整理本地发布附件")
    args = cli.parse_args()
    if not __debug__:
        raise SystemExit("请关闭 Python -O 优化，以保留版面检查。")
    if getattr(args, "local", None):
        args.local = args.local.resolve()
    os.chdir(ROOT)
    Path("tmp").mkdir(exist_ok=True)
    if args.cmd == "prepare":
        from inputs import prepare

        prepare(args.local)
        return
    check_environment()
    if args.cmd == "check":
        return
    from inputs import verify_materials

    verify_materials()
    if args.cmd == "preview":
        run("src/preview.py", args.id)
    elif args.cmd == "build":
        build()
    elif args.cmd == "verify":
        verify()
    elif args.cmd == "package":
        package()


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"操作失败。{exc}")
