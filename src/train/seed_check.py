"""Kiem tra do nhay theo seed + phien ban (rubric 2 muc kha/gioi).

Huan luyen lai E0-clean / GB (sieu tham so theo bai bao, vectorizer chi fit tren train) voi nhieu
seed khac nhau cho CA viec chia 70/15/15 LAN random_state cua model. So voi seed 42 cua artifact chinh.
Khong ghi de artifact nao. Chay:
    python -m train.seed_check --seeds 0 1 2 3 4 42 --out results/seed_check.csv
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split

from . import config as cfg
from . import data as data_mod
from .experiments import FEATURE_SETS
from .metrics import compute_metrics
from .models import build_model


def split(df, seed):
    y = df[cfg.LABEL].astype(int).values
    idx = np.arange(len(df))
    tr, tmp = train_test_split(idx, test_size=cfg.TEST_SIZE_TEMP, random_state=seed, stratify=y)
    va, te = train_test_split(tmp, test_size=cfg.VAL_SIZE_OF_TEMP, random_state=seed, stratify=y[tmp])
    return tr, va, te


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 42])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = data_mod.load_joined().reset_index(drop=True)
    num_cols, text_cols, _ = FEATURE_SETS["E0"]
    y = df[cfg.LABEL].astype(int).values
    rows = []
    for seed in args.seeds:
        tr, va, te = split(df, seed)
        t0 = time.time()
        X_tr, vec, sc = data_mod.build_matrix(df.iloc[tr], num_cols, text_cols, fit=True)
        X_te, _, _ = data_mod.build_matrix(df.iloc[te], num_cols, text_cols, vec, sc, fit=False)
        params = dict(cfg.MODEL_PARAMS_PAPER["GB"], random_state=seed)
        model = build_model("GB", params).fit(X_tr, y[tr])
        pred = model.predict(X_te)
        proba = model.predict_proba(X_te)[:, 1]
        m = compute_metrics(y[te], pred, proba)
        tp, tn, fp, fn = m["TP"], m["TN"], m["FP"], m["FN"]
        rows.append({"seed": seed, "n_test": len(te), "accuracy": m["accuracy"],
                     "recall": tp / (tp + fn), "fpr": fp / (fp + tn), "FN": fn, "FP": fp,
                     "sklearn": sklearn.__version__, "giay": round(time.time() - t0, 1)})
        print(rows[-1], flush=True)

    out = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    for k in ("accuracy", "recall", "fpr"):
        print(f"{k}: mean={out[k].mean():.4f} sd={out[k].std(ddof=0):.4f} min={out[k].min():.4f} max={out[k].max():.4f}")


if __name__ == "__main__":
    main()
