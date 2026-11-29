"""Gop log tho cua nhieu goi thanh 1 CSV (09 muc 3 #4, H6 trong 11-KE-HOACH-CHAY.md).

Chi dung stdlib. Tinh lai feature tu log tho bang extract_one() (khong tin
features.json trong VM). Ghep them cot tu manifest.csv (dong CUOI cua moi goi):
status, attempt, vm, os_release, python, pip, install_mode, Level (1=doc, 0=lanh).

Dung:
    python -m extractor.build_dataset ../runs/runA_malicious ../runs/runA_benign \
        --output results/runA_dataset.csv

Moi thu muc dau vao co dang  <dir>/out/<pkg>/...  va  <dir>/manifest.csv
(dung layout run_remote.sh ghi ra). Thu muc khong co out/ thi coi chinh no la out/.
"""

import argparse
import csv
from pathlib import Path

from .extract_one import extract_one

MANIFEST_COLS = ["class", "source", "sha256", "attempt", "status", "pip_exit_code",
                 "vm", "os_release", "kernel", "python", "pip", "setuptools", "install_mode",
                 "duration_s"]


def read_manifest(path: Path) -> dict:
    rows = {}
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows[r["package"]] = r          # dong sau ghi de dong truoc = lan thu cuoi
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    records, fieldnames = [], []
    for d in map(Path, args.dirs):
        out_dir = d / "out" if (d / "out").is_dir() else d
        manifest = read_manifest(d / "manifest.csv")
        prog_file = d / "progress.txt"
        done = None
        if prog_file.exists():          # run_remote.sh: chi goi da qua kiem ha tang moi vao progress
            done = {l.strip() for l in prog_file.read_text(encoding="utf-8").splitlines() if l.strip()}
        for pkg_dir in sorted(p for p in out_dir.iterdir() if p.is_dir()):
            if done is not None and pkg_dir.name not in done:
                print(f"[bo qua] {pkg_dir.name}: chua co trong progress.txt (loi ha tang/chua xong)")
                continue
            feat = extract_one(pkg_dir, pkg_dir.name)
            m = manifest.get(pkg_dir.name, {})
            for c in MANIFEST_COLS:
                feat[f"m_{c}"] = m.get(c, "")
            cls = m.get("class", "")
            feat["Level"] = {"malicious": 1, "benign": 0}.get(cls, "")
            feat["run_dir"] = str(d)
            if not m:
                print(f"[canh bao] {pkg_dir.name}: khong co trong manifest cua {d}")
            records.append(feat)
            for k in feat:
                if k not in fieldnames:
                    fieldnames.append(k)

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(records)

    n_mal = sum(1 for r in records if r["Level"] == 1)
    n_ben = sum(1 for r in records if r["Level"] == 0)
    print(f"Da ghi {len(records)} goi ({n_mal} doc, {n_ben} lanh) -> {args.output}")


if __name__ == "__main__":
    main()
