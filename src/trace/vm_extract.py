#!/usr/bin/env python3
"""Tach feature cho 1 goi NGAY SAU KHI trace_one.sh xong (QD-2, 10 muc 3.3-3.4).

Chi dung stdlib + thu muc extractor/ (cung cho voi file nay, hoac thu muc cha),
nen chay duoc trong VM ma khong cai them gi, khong dung toi moi truong do.

Dung (trong VM):
    python3 ~/analysis/vm_extract.py ~/analysis/out/<pkg> [--class malicious|benign]

Ket qua:
    out/<pkg>/features.json   - 78 cot tho cua extract_one() + khoi "_health"
    stdout: 1 dong "RAW ..." (so tho) + 1 dong "HEALTH ok|LOI ..."
Ma thoat: 0 = ok, 3 = co loi ha tang (so tho bang 0 o cho khong duoc bang 0).

Luu y: features.json tinh trong VM chi de xem nhanh. Host tinh lai tu log tho
bang extractor cua host (run_remote.sh) va lay ban cua host de cham diem, vi
goi doc chay bang user dysec co the sua file trong ~/analysis.
"""

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent):           # VM: ~/analysis/extractor ; repo: SanPhamTaiLap/extractor
    if (p / "extractor" / "extract_one.py").exists():
        sys.path.insert(0, str(p))
        break

from extractor.extract_one import extract_one   # noqa: E402

# So tho in ra moi goi va loi ha tang no bat duoc (10 muc 3.4)
RAW_KEYS = [
    ("install_status", "status"),
    ("Total_System_Calls", "syscalls"),
    ("Total_Paths", "paths"),
    ("Total_Entries", "tcp"),
    ("Total_Reads", "reads"),
    ("Direct_Dependency_Count", "direct_deps"),
]


def health_check(feat: dict, cls: str) -> list:
    """Tra ve danh sach loi ha tang. Rong = ok."""
    problems = []
    if feat.get("Total_System_Calls", 0) == 0:
        problems.append("syscalls=0 (strace khong gan duoc - xem ptrace_scope)")
    if feat.get("Total_Paths", 0) == 0:
        problems.append("paths=0 (opensnoop chet - xem sudoers/quyen root)")
    if feat.get("Total_Reads", 0) == 0:
        problems.append("reads=0 (filetop chet)")
    # Goi doc cai tu archive cuc bo, khong khai dependency thi tcp=0 la binh thuong
    # (mau test 08: 5/10 goi doc co tcp=0). Goi lanh luon tai tu PyPI nen tcp=0 la loi.
    if cls == "benign" and feat.get("Total_Entries", 0) == 0:
        problems.append("tcp=0 voi goi lanh (tcpstates rong - xem PYTHONUNBUFFERED)")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pkg_dir")
    ap.add_argument("--class", dest="cls", default="", choices=["", "malicious", "benign"])
    ap.add_argument("--no-write", action="store_true", help="chi in, khong ghi features.json")
    args = ap.parse_args()

    pkg_dir = Path(args.pkg_dir).expanduser()
    if not pkg_dir.is_dir():
        print(f"HEALTH LOI khong co thu muc {pkg_dir}")
        sys.exit(3)

    t0 = time.perf_counter()
    feat = extract_one(pkg_dir, pkg_dir.name)
    extract_ms = round((time.perf_counter() - t0) * 1000, 1)
    problems = health_check(feat, args.cls)
    feat["_health"] = {"ok": not problems, "problems": problems, "extract_ms": extract_ms}

    if not args.no_write:
        with open(pkg_dir / "features.json", "w", encoding="utf-8") as f:
            json.dump(feat, f, ensure_ascii=False)

    raw = " ".join(f"{short}={feat.get(key, '?')}" for key, short in RAW_KEYS)
    print(f"RAW {pkg_dir.name} {raw}")
    print("HEALTH ok" if not problems else "HEALTH LOI " + " | ".join(problems))
    sys.exit(0 if not problems else 3)


if __name__ == "__main__":
    main()
