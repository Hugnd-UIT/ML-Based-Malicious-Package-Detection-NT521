"""Phan tang recall goi doc theo KIEU TAN CONG (thay cho 'family', registry khong cong bo ho).
Nhom (heuristic tu ten/ban ghi, KHONG phai nhan tay; mot goi co the thuoc nhieu nhom):
  typosquat / combosquat : the t_* cua analysis/tags.py
  confusion  : version >= 99 trong ten file (dau hieu dependency confusion)
  poc_ctf    : ten chua poc/ctf/test/flag/verif/demo/example/plzignore/sample
  callback   : goi ket noi toi IP dich KHONG xuat hien trong traffic cua cac goi LANH cung run
Chay: python -m analysis.strata_ttp  -> results/strata_ttp.csv"""
import re
from pathlib import Path
import pandas as pd
from extractor.parse_tcp import ROW_RE
from .analyze_run import wilson

def ips(p):
    s = set()
    for line in open(p, errors="replace"):
        m = ROW_RE.match(line)
        if m: s.add(m.group("RADDR"))
    return s

VER = re.compile(r"-(\d+)[\d.]*(?:\.dev\d+)?\.tar\.gz$")
rows = []
for run in ("runA", "runB"):
    tag = pd.read_csv(f"results/{run}_analysis/tagged_dataset.csv")
    sc = pd.read_csv(f"results/{run}_scored_E0-clean.csv")[["Package_Name", "Level_pred"]]
    mal = tag[tag.Level == 1].merge(sc, on="Package_Name")
    ben_ips = set()
    for f in Path(f"../runs/{run}_benign/out").glob("*/*_tcptraces.txt"): ben_ips |= ips(f)
    cb = set()
    for f in Path(f"../runs/{run}_malicious/out").glob("*/*_tcptraces.txt"):
        if ips(f) - ben_ips: cb.add(f.parent.name)
    n = mal.Package_Name
    groups = {
        "typosquat": mal.t_typosquat == 1,
        "combosquat": mal.t_combosquat == 1,
        "dependency confusion (version>=99)": n.map(lambda x: bool((m := VER.search(x)) and int(m.group(1)) >= 99)),
        "PoC/CTF (theo ten)": n.str.contains(r"poc|ctf|test|flag|verif|demo|example|plzignore|sample", case=False, regex=True),
        "goi ve may chu ngoai (IP la)": n.isin(cb),
        "tat ca goi doc": n.notna(),
    }
    for g, mask in groups.items():
        k, N = int(mal[mask].Level_pred.sum()), int(mask.sum())
        lo, hi = wilson(k, N) if N else (float("nan"),) * 2
        rows.append({"run": run, "nhom": g, "n": N, "bat_duoc": k, "recall": round(k / N, 3) if N else None,
                     "ci_lo": round(lo, 3), "ci_hi": round(hi, 3)})
df = pd.DataFrame(rows); df.to_csv("results/strata_ttp.csv", index=False)
print(df.to_string(index=False))
