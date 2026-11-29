"""Chia queue goi LANH thanh 2 nhom theo dung ti le wheel/sdist cua tac gia (15-CACH-CAI-DAT.md).

Can cu: 100 log cai dat tho cua goi lanh tac gia cong bo (QUT-DV25_Benign_Raw_Data_Samples,
ca 100 goi deu nam trong CSV 14.271 goi): goi CHINH cai tu wheel 58, tu sdist 34, 8 goi khong
xac dinh (ten khong con tren PyPI / dung lai venv). Tinh tren 92 goi xac dinh duoc:
sdist = 34/92 = 37,0%.

Ap vao queue cua minh (moi goi deu co ca sdist lan wheel py3-none-any, xem select_new_packages.py):
  main    135 -> sdist round(135*34/92) = 50, wheel 85
  reserve  30 -> sdist round( 30*34/92) = 11, wheel 19
Gan ngau nhien co dinh (seed 42) - KHONG chon theo backend hay theo ket qua, de khach quan.
Chay lai cung seed ra dung 4 file nhu cu. Run A va Run B phai dung chung 4 file nay.

Chay (thu muc SanPhamTaiLap):
    python -m selection.split_benign
Ra:
    selection/work_queue_benign_wheel.csv          (FORCE_SDIST=0)
    selection/work_queue_benign_sdist.csv          (FORCE_SDIST=main)
    selection/work_queue_benign_reserve_wheel.csv
    selection/work_queue_benign_reserve_sdist.csv
"""

import argparse
import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUTHOR_WHEEL, AUTHOR_SDIST = 58, 34          # dem tu 100 log tho goi lanh cua tac gia


def read_queue(p: Path):
    with open(p, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write_queue(p: Path, fields, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def split(rows, seed):
    n_sdist = round(len(rows) * AUTHOR_SDIST / (AUTHOR_WHEEL + AUTHOR_SDIST))
    idx = list(range(len(rows)))
    random.Random(seed).shuffle(idx)
    pick = set(idx[:n_sdist])
    sdist = [r for i, r in enumerate(rows) if i in pick]          # giu thu tu goc trong queue
    wheel = [r for i, r in enumerate(rows) if i not in pick]
    return wheel, sdist


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    for src, tag in (("work_queue_benign.csv", ""), ("work_queue_benign_reserve.csv", "_reserve")):
        fields, rows = read_queue(HERE / src)
        names = [r["package"] for r in rows]
        assert len(names) == len(set(names)), f"{src}: trung ten goi"
        assert all(r["class"] == "benign" for r in rows), f"{src}: co dong khong phai benign"
        wheel, sdist = split(rows, args.seed + (1 if tag else 0))
        assert len(wheel) + len(sdist) == len(rows)
        assert not ({r["package"] for r in wheel} & {r["package"] for r in sdist})
        write_queue(HERE / f"work_queue_benign{tag}_wheel.csv", fields, wheel)
        write_queue(HERE / f"work_queue_benign{tag}_sdist.csv", fields, sdist)
        print(f"{src}: {len(rows)} goi -> wheel {len(wheel)} + sdist {len(sdist)} "
              f"(sdist {100 * len(sdist) / len(rows):.1f}%, tac gia {100 * AUTHOR_SDIST / (AUTHOR_WHEEL + AUTHOR_SDIST):.1f}%)")
    print("Ghi: selection/work_queue_benign{,_reserve}_{wheel,sdist}.csv  (seed", args.seed, ")")


if __name__ == "__main__":
    main()
