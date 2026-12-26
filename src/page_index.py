"""为逐题索引补入两个 A4 版本的起止页。保持原有列的顺序。"""

import csv
import json
import sys
from pathlib import Path

INDEX = Path("output/408大观·逐题索引.csv")
EDITIONS = {
    "A4纸笔": Path("tmp/workbook/layout.json"),
    "A4紧凑": Path("tmp/workbook/compact/layout.json"),
}


def update(check=False):
    with INDEX.open(encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))
    for label, layout in EDITIONS.items():
        items = json.loads(layout.read_text("utf8"))["q"]
        lookup = {item["id"]: item for item in items}
        assert len(lookup) == len(items) == len(rows) == 893
        for row in rows:
            key = f"{row['招生年份']}-{int(row['原题号']):02}"
            q = lookup[key]
            assert q["serial"] == int(row["逐题版PDF页"]) and q["idx"] == int(
                row["专题编号"]
            )
            for field, suffix in (("page", "起始页"), ("end", "结束页")):
                value = str(q[field])
                if check:
                    assert row[label + suffix] == value, (label, key, suffix)
                else:
                    row[label + suffix] = value
    if not check:
        with INDEX.open("w", encoding="utf-8-sig", newline="") as fp:
            writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(f"{len(rows)} 道题的两册 A4 页码已{'核对' if check else '写入'}。")


if __name__ == "__main__":
    update("--check" in sys.argv)
