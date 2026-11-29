"""Cham diem 1 goi ngay sau khi thu xong (QD-2, 10 muc 3.3, H4 trong 11-KE-HOACH-CHAY.md).

Dung lai load_artifact() + score() cua train/score.py, khong doi logic cham.

Hai nguon feature (dung 1 hoac ca hai):
  --pkg-dir out/<pkg>   tinh lai tu log tho bang extractor cua HOST (nguon chinh)
  --json features.json  ban do vm_extract.py tinh trong VM
Neu co ca hai: cham ban cua host, so voi ban VM, lech o cot nao trong 36 cot thi bao.

Chay:
    python -m train.score_one --pkg-dir D:/traces/out/<pkg> --json D:/traces/out/<pkg>/features.json \
        --label malicious --log results/live_scores.csv \
        --artifact artifacts/pipeline_E0-clean_GB.pkl --artifact artifacts/pipeline_E1_GB.pkl

Stack: artifact train bang scikit-learn 1.3.2. Phai chay bang Python co dung
sklearn 1.3.2 (da kiem: Python 3.12 + sklearn 1.3.2 + numpy 1.26.4 + pandas 2.1.4
cho --self-test 2141 = 0.9809, khop luc train). sklearn khac ban -> dung lai.
"""

import argparse
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import sklearn

from . import config as cfg
from .score import load_artifact, score

REQUIRED_SKLEARN = "1.3.2"
DEFAULT_ARTIFACTS = ["pipeline_E0-clean_GB.pkl", "pipeline_E1_GB.pkl", "pipeline_E2_GB.pkl"]
LABELS = {"malicious": 1, "benign": 0}


def artifact_tag(path: Path) -> str:
    return path.stem.replace("pipeline_", "")


def compare(host: dict, vm: dict, cols) -> list:
    diffs = []
    for c in cols:
        a, b = host.get(c), vm.get(c)
        if str(a) != str(b):
            diffs.append(c)
    return diffs


def main():
    ap = argparse.ArgumentParser(description="Cham diem 1 goi (inline)")
    ap.add_argument("--pkg-dir", help="thu muc log tho cua 1 goi (layout flat)")
    ap.add_argument("--json", help="features.json do vm_extract.py ghi")
    ap.add_argument("--artifact", action="append",
                    help="co the lap lai; mac dinh E0-clean_GB, E1_GB, E2_GB")
    ap.add_argument("--label", choices=["malicious", "benign"], help="nhan that (de in dung/sai)")
    ap.add_argument("--log", help="CSV ghi them 1 dong moi lan cham")
    ap.add_argument("--allow-sklearn-mismatch", action="store_true")
    args = ap.parse_args()

    if sklearn.__version__ != REQUIRED_SKLEARN and not args.allow_sklearn_mismatch:
        sys.exit(f"[DUNG] sklearn {sklearn.__version__} != {REQUIRED_SKLEARN}: artifact co the load "
                 f"duoc nhung cho so sai am tham (10 muc 3.2). Dung venv co sklearn {REQUIRED_SKLEARN}.")
    if not args.pkg_dir and not args.json:
        sys.exit("Can --pkg-dir hoac --json")

    vm_feat = None
    if args.json:
        with open(args.json, encoding="utf-8") as f:
            vm_feat = json.load(f)

    t_extract_ms = ""
    if args.pkg_dir:
        from extractor.extract_one import extract_one
        pkg_dir = Path(args.pkg_dir)
        t0 = time.perf_counter()
        feat = extract_one(pkg_dir, pkg_dir.name)
        t_extract_ms = round((time.perf_counter() - t0) * 1000, 1)   # latency sau khi co log tho
        source = "host"
    else:
        feat = {k: v for k, v in vm_feat.items() if not k.startswith("_")}
        source = "vm"

    arts = [Path(a) for a in (args.artifact or [cfg.ARTIFACT_DIR / n for n in DEFAULT_ARTIFACTS])]
    df = pd.DataFrame([feat])

    results = []
    t_predict_ms = ""
    for path in arts:
        art = load_artifact(path)
        t0 = time.perf_counter()
        out = score(df, art)
        if not results:       # chi do artifact dau (E0-clean): vectorize + predict, khong tinh thoi gian load .pkl
            t_predict_ms = round((time.perf_counter() - t0) * 1000, 1)
        results.append((artifact_tag(path), int(out["Level_pred"].iloc[0]),
                        float(out["proba_malicious"].iloc[0])))

    diffs = []
    if vm_feat is not None and source == "host":
        diffs = compare(feat, vm_feat, cfg.NUM_COLS + cfg.TEXT_COLS)

    pkg = feat.get(cfg.KEY, "?")
    parts = []
    for tag, pred, proba in results:
        word = "DOC " if pred == 1 else "LANH"
        mark = ""
        if args.label:
            mark = " dung" if pred == LABELS[args.label] else " SAI"
        parts.append(f"{tag}: {word} {proba:.3f}{mark}")
    print(f"SCORE {pkg} [{args.label or '?'}] " + " | ".join(parts))
    if diffs:
        print(f"[canh bao] feature VM khac host o {len(diffs)} cot: {diffs[:8]} - dung ban host")

    if args.log:
        log = Path(args.log)
        header = (["timestamp", "package", "label", "feature_source", "vm_host_diff_cols",
                   "install_status", "Total_System_Calls", "Total_Paths",
                   "Total_Entries", "Total_Reads", "Direct_Dependency_Count"]
                  + [f"{t}_{k}" for t, _, _ in results for k in ("pred", "proba")]
                  + ["t_extract_ms", "t_predict_ms"])
        log.parent.mkdir(parents=True, exist_ok=True)
        if log.exists():                  # log cu khac cot (vd chua co cot thoi gian) -> giu lai, mo file moi
            with open(log, newline="", encoding="utf-8") as f:
                old = next(csv.reader(f), [])
            if old != header:
                log.rename(log.with_name(log.name + ".old." + datetime.now().strftime("%Y%m%d%H%M%S")))
        new = not log.exists()
        with open(log, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(header)
            w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), pkg,
                        args.label or "", source, ";".join(diffs),
                        feat.get("install_status", ""), feat.get("Total_System_Calls", ""),
                        feat.get("Total_Paths", ""), feat.get("Total_Entries", ""),
                        feat.get("Total_Reads", ""), feat.get("Direct_Dependency_Count", "")]
                       + [x for _, pred, proba in results for x in (pred, f"{proba:.6f}")]
                       + [t_extract_ms, t_predict_ms])


if __name__ == "__main__":
    main()
