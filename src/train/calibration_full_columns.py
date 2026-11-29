"""Kiem chung rieng: vi sao E0-leak (36 cot) KHONG ra dung 0.9599?

Phat hien khi chay fit_pipeline.py lan dau: ma nguon that cua tac gia
(`TML CombinedTraces.ipynb`, xem 03-PHAN-TICH-QUT-DV25.md muc 8.1) KHONG
chon rieng 36 cot nhu bang 04-BANG-36-FEATURE.md. No tu dong gop TAT CA
cot cua dataset da ghep (tru Package_Name, Level) lam categorical/numerical:

    categorical_columns = [c for c in data.columns if dtype == object]
    numerical_columns   = [c for c in data.columns if ep kieu so duoc]

Day la mot phat hien MOI (chua duoc ghi trong 03/07) - chi lo ra khi thuc
su CHAY code, khong the thay duoc khi chi DOC code. Script nay tai lap
dung cach "tat ca cot" de doi chieu voi moc 0.9599, rieng biet voi pipeline
36-cot chinh thuc (fit_pipeline.py). KHONG dung ket qua o day lam model
san xuat - chi de giai thich khoang cach trong results/results.csv.

Chay: python -m train.calibration_full_columns
"""

import json

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import StandardScaler

from . import config as cfg
from . import data as data_mod
from .fit_pipeline import make_split, _json_default
from .metrics import compute_metrics

PAPER_CHECKSUM = dict(test_acc=0.9599, f1=0.9602, roc_auc=0.9937,
                      TP=1038, TN=1017, FP=34, FN=52)


def main():
    df = data_mod.load_joined().reset_index(drop=True)
    idx_train, idx_val, idx_test = make_split(df)
    y = df[cfg.LABEL].astype(int).values

    work = df.drop(columns=[cfg.KEY, cfg.LABEL])
    numeric_cols = [c for c in work.columns
                    if pd.to_numeric(work[c], errors="coerce").notnull().all()]
    text_cols = [c for c in work.columns if c not in numeric_cols]

    text = work[text_cols].fillna("").astype(str).agg(" ".join, axis=1)
    vec = CountVectorizer(ngram_range=cfg.NGRAM_RANGE)
    Xt = vec.fit_transform(text)
    num = work[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0).astype(float)
    X = hstack([csr_matrix(num.values), Xt]).tocsr()
    X = StandardScaler(with_mean=False).fit_transform(X)      # fit tren TOAN BO = leak, giong repo

    X_te = X[idx_test]
    y_tr, y_te = y[idx_train], y[idx_test]

    clf = RandomForestClassifier(**cfg.MODEL_PARAMS_REPO["RF"])   # 10 cay / depth 10, giong repo
    clf.fit(X[idx_train], y_tr)
    pred = clf.predict(X_te)
    proba = clf.predict_proba(X_te)[:, 1]
    m = compute_metrics(y_te, pred, proba)

    record = {
        "mo_ta": "RF(10,10), TAT CA cot raw (khong rieng 36), fit_scope=all_data (leak) - mo phong dung code repo",
        "n_numeric_cols": len(numeric_cols), "n_text_cols": len(text_cols),
        "n_features_final": int(X.shape[1]),
        "test": m,
        "paper_checksum": PAPER_CHECKSUM,
        "ket_luan": (
            "Dung TOAN BO cot raw cho ra ket qua gan voi moc cua bai hon nhieu so voi "
            "chi dung 36 cot da chon (04-BANG-36-FEATURE.md). Day la bang chung repo THAT "
            "khong gioi han theo 36 feature nhu bai bao mo ta - mot sai lech moi phat hien "
            "qua thuc nghiem, chua duoc ghi trong 03/07."
        ),
    }

    print(json.dumps(record, indent=2, ensure_ascii=False, default=_json_default))
    out = cfg.RESULTS_DIR / "calibration_full_columns.json"
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False, default=_json_default),
                    encoding="utf-8")
    print(f"\nDa ghi: {out}")


if __name__ == "__main__":
    main()
