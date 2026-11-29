"""Kiem chung extractor tren bo mau raw cua tac gia (06-THIET-KE-EXTRACTOR.md muc 10).

Chi goi malicious trong QUT-DV25_Datasets/QUT-DV_Raw_Datasets co DU CA 5 loai
log (strace/opensnoop/tcp/filetop/install). Benign chi co strace+tcp (+1 phan
opensnoop) trong bo mau nay nen khong kiem duoc Filetop/Install cho lop lanh.

Chay: python -m extractor.verify_against_raw
"""

import glob
from pathlib import Path

import pandas as pd

from train import config as cfg
from .parse_filetop import parse_filetop
from .parse_install import parse_install
from .parse_opensnoop import parse_opensnoop
from .parse_strace import parse_strace
from .parse_tcp import parse_tcp

RAW_ROOT = cfg.PROJECT_ROOT / "QUT-DV25_Datasets" / "QUT-DV_Raw_Datasets"
MAL_ROOT = RAW_ROOT / "QUT-DV25_Malicious_Raw_Data_Samples"

NUMERIC_COLS_TO_CHECK = [
    "Total_System_Calls", "Unique_System_Calls",
    "IO_Operations", "File_Operations", "Network_Operations",
    "Time_Operations", "Security_Operations", "Process_Management_Operations",
    "Root_DIR_Installation", "Temporary_DIR_Installation", "Home_DIR_Installation",
    "User_Access", "Sys_Access", "Etc_DIR_Installation", "Other_DIR_Installation",
    "Local_IP_Address_Access", "Remote_IP_Address_Access",
    "Local_Port_Access", "Remote_Port_Access",
    "Total_Dependency_Count", "Direct_Dependency_Count", "Indirect_Dependency_Count",
]
PATTERN_1_5 = [f"Pattern_{k}" for k in range(1, 6)]
PATTERN_6_10 = [f"Pattern_{k}" for k in range(6, 11)]


def load_ground_truth():
    dfs = {}
    for g in cfg.FILE_GROUPS:
        p = cfg.DATA_DIR / f"QUT-DV25_{g}_Traces" / f"QUT-DV25_{g}_Traces.csv"
        dfs[g] = pd.read_csv(p, dtype=str)
    df = dfs["SysCall"]
    for g in ["Opensnoop", "TCP", "Filetop", "Install", "Pattern"]:
        df = df.merge(dfs[g], on="Package_Name", suffixes=("", f"_{g}"))
    return df.set_index("Package_Name")


def extract_from_raw_malicious(pkg: str) -> dict:
    feat = {}
    strace_files = list((MAL_ROOT / "QUT-DV25_Pattern_Traces" / pkg).glob("strace_output_*"))
    feat.update(parse_strace(strace_files))

    op_file = MAL_ROOT / "QUT-DV25_Opensnoop_Traces" / f"{pkg}_opensnoop_trace.txt"
    feat.update(parse_opensnoop(op_file))

    tcp_file = MAL_ROOT / "QUT-DV25_TCP_Traces" / f"{pkg}_tcptraces.txt"
    feat.update(parse_tcp(tcp_file))

    ft_file = MAL_ROOT / "QUT-DV25_Filetop_Traces" / f"{pkg}_filetop_trace.txt"
    feat.update(parse_filetop(ft_file))

    inst_file = MAL_ROOT / "QUT-DV25_Installation_Traces" / f"{pkg}_install_log.txt"
    feat.update(parse_install(inst_file, pkg))

    return feat


def main():
    pkgs = sorted(p.name for p in (MAL_ROOT / "QUT-DV25_Pattern_Traces").iterdir() if p.is_dir())
    print(f"So goi malicious co du 5 loai log: {len(pkgs)}")

    gt = load_ground_truth()

    numeric_match = {c: [] for c in NUMERIC_COLS_TO_CHECK}
    pattern15_match = []
    pattern610_match = []
    errors = []

    for pkg in pkgs:
        if pkg not in gt.index:
            errors.append((pkg, "khong co trong ground truth"))
            continue
        try:
            feat = extract_from_raw_malicious(pkg)
        except Exception as e:
            errors.append((pkg, str(e)))
            continue

        row = gt.loc[pkg]
        for c in NUMERIC_COLS_TO_CHECK:
            gt_val = row[c] if c in row else row.get(f"{c}_Install", None)
            try:
                ok = abs(float(feat.get(c, 0)) - float(gt_val)) < 1e-6
            except (TypeError, ValueError):
                ok = False
            numeric_match[c].append(ok)

        p15_ok = all(feat.get(p) == row.get(p) for p in PATTERN_1_5)
        pattern15_match.append(p15_ok)
        p610_ok = all(feat.get(p) == row.get(p) for p in PATTERN_6_10)
        pattern610_match.append(p610_ok)

    n = len(pkgs) - len(errors)
    print(f"\nSo goi xu ly duoc: {n} / {len(pkgs)} (loi: {len(errors)})")
    for pkg, err in errors[:5]:
        print(f"  loi {pkg}: {err}")

    print(f"\n{'Cot':40s} {'Khop':>8s} {'Ty le':>8s}")
    for c in NUMERIC_COLS_TO_CHECK:
        vals = numeric_match[c]
        rate = sum(vals) / len(vals) if vals else 0
        flag = "OK" if rate >= 0.95 else "<95%"
        print(f"{c:40s} {sum(vals):>5d}/{len(vals):<3d} {rate:>7.1%}  {flag}")

    rate15 = sum(pattern15_match) / len(pattern15_match) if pattern15_match else 0
    rate610 = sum(pattern610_match) / len(pattern610_match) if pattern610_match else 0
    print(f"\n{'Pattern_1..5 (chuoi tuyet doi)':40s} {sum(pattern15_match):>5d}/{len(pattern15_match):<3d} {rate15:>7.1%}  "
          f"{'OK' if rate15 >= 0.95 else '<95%'}")
    print(f"{'Pattern_6..10 (chuoi tuyet doi)':40s} {sum(pattern610_match):>5d}/{len(pattern610_match):<3d} {rate610:>7.1%}  "
          f"(khong yeu cau khop - chi bao cao, xem 06 muc 3.5)")


if __name__ == "__main__":
    main()
