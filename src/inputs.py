"""固定上游版本，只将清单中的文件写到本地。"""

import hashlib
import io
import json
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from urllib.request import urlopen

LOCK = json.loads(Path("inputs.lock.json").read_text("utf8"))
FILES = LOCK["sha256"]
OFFICIAL = "sources/official/"
PACKAGES = "tmp/packages/preview/"


def normalized(path, data):
    if Path(path).suffix in (".typ", ".svg", ".py", ".json"):
        return data.replace(b"\r\n", b"\n")
    return data


def matches(path, data):
    return hashlib.sha256(normalized(path, data)).hexdigest() == FILES[path]


def missing():
    return [
        p
        for p in FILES
        if not Path(p).is_file() or not matches(p, Path(p).read_bytes())
    ]


def verify_materials():
    bad = missing()
    if bad:
        raise SystemExit(
            f"有 {len(bad)} 个输入文件缺失或版本不符，例如 {bad[0]}。请先运行 python daguan.py prepare"
        )


def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)


def write_checked(name, data):
    path = Path(name)
    if not matches(name, data):
        raise ValueError(f"校验失败，未写入 {name}。请核对上游版本。")
    if path.exists():
        raise ValueError(f"{name} 已有本地修改。请将修改另存到项目外再重试。")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as target:
        target.write(normalized(name, data))


def fetch_file(name):
    if name == "sources/anki27.zip":
        url = LOCK["recall"]
    else:
        version = LOCK["official"]
        relative = quote(name.removeprefix(OFFICIAL))
        url = f"https://raw.githubusercontent.com/DzmingLi/408-official-resources/{version}/{relative}"
    write_checked(name, download(url))


def fetch_package(key, wanted):
    package, version = key.split("/")
    tar = download(f"https://packages.typst.org/preview/{package}-{version}.tar.gz")
    with tarfile.open(fileobj=io.BytesIO(tar), mode="r:gz") as archive:
        for member in archive:
            name = PACKAGES + key + "/" + str(PurePosixPath(member.name))
            if member.isfile() and name in wanted:
                write_checked(name, archive.extractfile(member).read())


def prepare(local=None):
    todo = missing()
    if local:
        for name in todo:
            write_checked(name, (local / name).read_bytes())
    else:
        packages = {}
        with ThreadPoolExecutor(max_workers=5) as pool:
            jobs = []
            for name in todo:
                if name.startswith(PACKAGES):
                    key = "/".join(name.removeprefix(PACKAGES).split("/")[:2])
                    packages.setdefault(key, set()).add(name)
                else:
                    jobs.append(pool.submit(fetch_file, name))
            jobs.extend(
                pool.submit(fetch_package, key, files)
                for key, files in packages.items()
            )
            for job in jobs:
                job.result()
    verify_materials()
    print(f"输入文件校验通过，共 {len(FILES)} 个，本次补充 {len(todo)} 个。")
