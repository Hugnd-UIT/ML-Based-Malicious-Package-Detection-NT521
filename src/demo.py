"""Demo (slide 20): CUNG MOT goi doc, hai ban - nguyen ban va ban them dependency that.

Chay lai tu LOG THO co san (khong can VM, khong can chay ma doc):
    cd SanPhamTaiLap
    python demo.py                      # goi mac dinh: pyrogrom-0.3.tar.gz
    python demo.py --pkg permsupping-1.0.0.tar.gz

Cac buoc in ra:  log tho -> 36 dac trung -> xac suat doc -> nhan  (mo hinh DySec-36).
Dau vao: runs/runB_malicious/out/<goi>  (ban goc)  va  runs/runB_cf_malicious/out/<goi>  (ban them
install_requires=["requests","aiohttp"], payload khong doi).
Chi DOC log van ban (strace/opensnoop/filetop/tcpstates/pip log); khong thuc thi bat ky ma nao cua goi.
"""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd

from extractor.extract_one import extract_one
from train.score import load_artifact, score

ROOT = Path(__file__).resolve().parent
# Hai cach bo tri: (a) bo demo dong goi san (slide/3_Khanh-Dang/demo): log nam trong log-demo/;
# (b) trong repo day du: log nam trong ../runs/
if (ROOT / "log-demo").is_dir():
    DEFAULT_ORIG, DEFAULT_CF = ROOT / "log-demo" / "goc", ROOT / "log-demo" / "phan-chung"
else:
    DEFAULT_ORIG = ROOT.parent / "runs" / "runB_malicious" / "out"
    DEFAULT_CF = ROOT.parent / "runs" / "runB_cf_malicious" / "out"
MODEL_NAME = "DySec-36"
ARTIFACT_FILE = "pipeline_E0-clean_GB.pkl"


def run_one(pkg_dir, pkg, art):
    t0 = time.time()
    feat = extract_one(pkg_dir, pkg)
    t_extract = (time.time() - t0) * 1000
    df = pd.DataFrame([feat])
    df["Package_Name"] = pkg
    t1 = time.time()
    o = score(df, art).iloc[0]
    res = (float(o["proba_malicious"]), int(o["Level_pred"]), (time.time() - t1) * 1000)
    return feat, res, t_extract


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", default="pyrogrom-0.3.tar.gz")
    ap.add_argument("--orig", default=str(DEFAULT_ORIG))
    ap.add_argument("--cf", default=str(DEFAULT_CF))
    args = ap.parse_args()

    dirs = [("NGUYÊN BẢN (0 dependency)", Path(args.orig) / args.pkg),
            ("THÊM 2 DEPENDENCY (payload không đổi)", Path(args.cf) / args.pkg)]
    for _, d in dirs:
        if not d.is_dir():
            sys.exit(f"Khong thay thu muc log: {d}\n(can thu muc log-demo/ cua bo demo, hoac runs/ cua repo day du)")

    art = load_artifact(str(ROOT / "artifacts" / ARTIFACT_FILE))
    print("=" * 78)
    print(f"DEMO  gói: {args.pkg}   (gói độc, đã gỡ khỏi PyPI; chỉ đọc log, không chạy mã)")
    print("=" * 78)
    out = []
    for label, d in dirs:
        print(f"\n--- {label}")
        print(f"[1] log thô      : {d}")
        feat, (p, pred, ms), t_ex = run_one(d, args.pkg, art)
        print(f"[2] 36 đặc trưng : trích trong {t_ex:.0f} ms")
        print(f"      install_status          = {feat.get('install_status')}")
        print(f"      Direct_Dependency_Count = {feat.get('Direct_Dependency_Count')}")
        print(f"      Total_Dependency_Count  = {feat.get('Total_Dependency_Count')}")
        print(f"      Total_System_Calls      = {feat.get('Total_System_Calls')}")
        print("[3] xác suất độc -> [4] nhãn")
        print(f"      {MODEL_NAME:9s} proba_độc = {p:.4f}   ->  {'ĐỘC' if pred == 1 else 'LÀNH'}   (chấm {ms:.1f} ms)")
        out.append((label, feat, p, pred))
    print("\n" + "=" * 78)
    a, b = out[0][2], out[1][2]
    print(f"KẾT LUẬN: cùng payload; thêm 2 dòng install_requires làm xác suất độc ({MODEL_NAME}) tụt {a:.4f} -> {b:.4f}.")
    print("=" * 78)


if __name__ == "__main__":
    main()
