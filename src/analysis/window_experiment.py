"""Thi nghiem "thoi gian chay" (YC_R49): neu cua so quan sat ngan hon 120 s thi recall/FPR doi the nao?

Cat log strace theo moc thoi gian (moi dong strace co HH:MM:SS) tai T giay ke tu dong strace dau
tien cua goi, roi tinh lai feature va cham bang model E0-clean.

GIOI HAN (phai ghi trong bao cao): chi cat duoc strace. opensnoop khong co cot thoi gian,
tcpstates chi co cot MS (khong co moc tuyet doi), filetop gop theo khoi 5 s khong gan duoc
voi moc cua strace; ba loai nay giu nguyen day du. Vi vay ket qua do tac dong cua viec cat
strace (SysCall 6 + Pattern 10 = 16/36 cot), khong phai cua cua so ngan that su.
T = 120 phai cho ra dung feature goc (kiem tra tu dong, in "KIEM TRA T=120").

Chay (host, venv-score):
    python -m analysis.window_experiment ../runs/runA_malicious ../runs/runA_benign \
        --artifact artifacts/pipeline_E0-clean_GB.pkl --windows 30 60 90 120 --out results/window_exp.csv
"""

import argparse
import gzip
import re
import shutil
import tempfile
from pathlib import Path

import pandas as pd

from extractor.build_dataset import read_manifest
from extractor.extract_one import extract_one
from train.score import load_artifact, score

TS_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})")


def _lines(path: Path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8", errors="ignore") as f:
        return f.read().splitlines()


def _sec(line):
    m = TS_RE.match(line)
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) if m else None


def cut_package(src: Path, dst: Path, t_limit: int):
    dst.mkdir(parents=True, exist_ok=True)
    stfiles = sorted(src.glob("strace_output_*"))
    firsts = []
    data = {}
    for p in stfiles:
        ls = _lines(p)
        data[p] = ls
        for ln in ls:
            s = _sec(ln)
            if s is not None:
                firsts.append(s)
                break
    t0 = min(firsts) if firsts else 0
    span = 0
    for f in src.iterdir():
        if f.is_dir() or f in data:
            continue
        shutil.copy2(f, dst / f.name)
    for p, ls in data.items():
        keep, ok = [], True
        for ln in ls:
            s = _sec(ln)
            if s is not None:
                span = max(span, (s - t0) % 86400)
                ok = ((s - t0) % 86400) <= t_limit
            if ok:
                keep.append(ln)
        out = dst / p.name
        text = "\n".join(keep) + ("\n" if keep else "")
        if p.suffix == ".gz":
            with gzip.open(out, "wt", encoding="utf-8") as g:
                g.write(text)
        else:
            out.write_text(text, encoding="utf-8")
    return span     # so giay giua dong strace dau va cuoi (lay tu ban cat, T lon -> day du)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("--artifact", required=True)
    ap.add_argument("--windows", nargs="+", type=int, default=[30, 60, 90, 120])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    art = load_artifact(args.artifact)
    rows = []
    for d in map(Path, args.run_dirs):
        out_dir = d / "out" if (d / "out").is_dir() else d
        manifest = read_manifest(d / "manifest.csv")
        prog = d / "progress.txt"
        done = {l.strip() for l in prog.read_text(encoding="utf-8").splitlines() if l.strip()} if prog.exists() else None
        for pkg_dir in sorted(p for p in out_dir.iterdir() if p.is_dir()):
            if done is not None and pkg_dir.name not in done:
                continue
            cls = manifest.get(pkg_dir.name, {}).get("class", "")
            if cls not in ("malicious", "benign"):
                continue
            full = extract_one(pkg_dir, pkg_dir.name)
            for T in args.windows:
                with tempfile.TemporaryDirectory() as td:
                    dst = Path(td) / pkg_dir.name
                    span = cut_package(pkg_dir, dst, T)
                    feat = extract_one(dst, pkg_dir.name)
                o = score(pd.DataFrame([feat]), art)
                same = int(all(str(feat.get(k)) == str(full.get(k)) for k in
                               ("Total_System_Calls", "Process_Management_Operations", "Pattern_1")))
                rows.append({"package": pkg_dir.name, "class": cls, "T": T,
                             "pred": int(o["Level_pred"].iloc[0]), "proba": float(o["proba_malicious"].iloc[0]),
                             "syscalls": feat.get("Total_System_Calls"), "strace_span_s": span, "same_as_full": same})

    df = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    print("T(s) | N doc | recall | N lanh | FPR")
    for T, g in df.groupby("T"):
        m, b = g[g["class"] == "malicious"], g[g["class"] == "benign"]
        rec = f"{(m['pred']==1).mean()*100:.1f}%" if len(m) else "-"
        fpr = f"{(b['pred']==1).mean()*100:.1f}%" if len(b) else "-"
        print(f"{T:4d} | {len(m):5d} | {rec:>6} | {len(b):6d} | {fpr}")
    sp = df[df["T"] == max(args.windows)]["strace_span_s"]
    print(f"Thoi gian strace thuc te moi goi (T={max(args.windows)}): trung vi {sp.median():.0f}s, "
          f"p95 {sp.quantile(0.95):.0f}s, max {sp.max():.0f}s -> neu nho hon cac moc T thi cat khong doi gi")
    full_t = max(args.windows)
    chk = df[df["T"] == full_t]["same_as_full"]
    print(f"KIEM TRA T={full_t}: {int(chk.sum())}/{len(chk)} goi cho feature trung ban goc")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
