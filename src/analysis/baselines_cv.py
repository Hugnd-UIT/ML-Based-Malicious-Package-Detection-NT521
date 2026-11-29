"""So sanh static baseline vs dynamic tren CUNG tap goi moi (YC_R49: "doi chieu phan tich dong
voi metadata/static baseline").

Giao thuc: lap lai 10 seed x StratifiedKFold(5) tren cac goi co ca feature dong lan feature tinh.
Moi seed cho 1 bo du doan out-of-fold -> tinh recall/FPR/F1; bao cao trung binh va do lech giua cac seed.
Ba bo feature: static (s_* tu extractor/static_scan.py), dynamic (22 cot so cua bang 36 feature,
khong dung 14 cot text de giu cung 1 loai model so voi static), ket hop.

CANH BAO khi dien giai:
  - Day la CV TRONG 270 goi moi (huan luyen lai tren chinh tap nay). KHONG cung giao thuc voi
    RQ3 (train CSV tac gia -> test 270 goi). Dong "model tac gia" lay tu --scores de doi chieu.
  - 270 goi la it; do lech giua seed chi do do on dinh cua cach chia, khong phai sai so lay mau.
Chay:
    python -m analysis.baselines_cv --dataset results/runA_dataset.csv \
        --static ../runs/static_malicious.csv ../runs/static_benign.csv \
        --scores results/runA_E0.csv --out results/baselines_cv.csv
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from train import config as cfg
from .analyze_run import metrics


def models(seed):
    return {
        "GB": GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=seed),
        "RF": RandomForestClassifier(n_estimators=200, max_depth=8, random_state=seed),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--static", nargs="+", required=True)
    ap.add_argument("--scores", help="train.score output (model tac gia) de doi chieu")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    ds = pd.read_csv(args.dataset)
    ds = ds[ds["Level"].isin([0, 1])].copy()
    st = pd.concat([pd.read_csv(p) for p in args.static], ignore_index=True)
    st = st[st.get("s_error", "").fillna("") == ""].drop_duplicates("package")
    s_cols = [c for c in st.columns if c.startswith("s_") and c != "s_error"]
    df = ds.merge(st[["package"] + s_cols], left_on="Package_Name", right_on="package", how="inner")
    n_drop = len(ds) - len(df)
    y = df["Level"].astype(int).values
    n_folds = min(5, int(min(np.bincount(y, minlength=2))))
    if n_folds < 2:
        raise SystemExit(f"Qua it goi o 1 lop de CV ({np.bincount(y, minlength=2)})")
    sets = {
        "static": df[s_cols].apply(pd.to_numeric, errors="coerce").fillna(0).values,
        "dynamic": df[cfg.NUM_COLS].apply(pd.to_numeric, errors="coerce").fillna(0).values,
    }
    sets["dynamic+static"] = np.hstack([sets["dynamic"], sets["static"]])

    rows = []
    for fs, X in sets.items():
        for mname in ("GB", "RF"):
            per_seed = []
            for seed in range(args.seeds):
                cv = StratifiedKFold(n_folds, shuffle=True, random_state=seed)
                pred = cross_val_predict(models(seed)[mname], X, y, cv=cv)
                per_seed.append(metrics(y, pred))
            r = {"feature_set": fs, "model": mname, "n": len(y), "seeds": args.seeds, "folds": n_folds}
            for k in ("recall", "fpr", "f1", "accuracy"):
                v = np.array([m[k] for m in per_seed], dtype=float)
                r[f"{k}_mean"], r[f"{k}_sd"] = float(np.nanmean(v)), float(np.nanstd(v))
            rows.append(r)

    if args.scores:
        sc = pd.read_csv(args.scores)
        j = df.merge(sc[["Package_Name", "Level_pred"]], on="Package_Name")
        m = metrics(j["Level"].astype(int), j["Level_pred"].astype(int))
        rows.append({"feature_set": "dynamic 36 (train CSV tac gia -> test 270)", "model": "GB E0-clean",
                     "n": len(j), "seeds": 1, "recall_mean": m["recall"], "fpr_mean": m["fpr"],
                     "f1_mean": m["f1"], "accuracy_mean": m["accuracy"]})
    out = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    pd.set_option("display.width", 200)
    print(out.round(3).to_string(index=False))
    print(f"\n[{n_drop} goi bi loai vi thieu ket qua quet tinh] -> {args.out}")


if __name__ == "__main__":
    main()
