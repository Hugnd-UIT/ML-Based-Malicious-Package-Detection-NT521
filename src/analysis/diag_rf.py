"""Chan doan: vi sao RF (sieu tham so bai bao) chi dat ~0,90 trong khi bai ghi 0,9599?

Giu NGUYEN du lieu, cach chia 70/15/15 (seed 42), vectorizer/scaler cua E0-clean; chi doi sieu
tham so RF va so cot dau vao. Gia thuyet: max_depth=8 qua nong cho ~1.500+ cot n-gram thua, va
max_features='sqrt' khien moi lan tach chi xet mot phan nho cot (phan lon la n-gram hiem).
Chay: python -m analysis.diag_rf  -> results/diag_rf.csv
"""
import time
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from train import config as cfg, data as data_mod, experiments as exp_mod
from train.fit_pipeline import make_split

df = data_mod.load_joined()
y = df[cfg.LABEL].astype(int).values
itr, iva, ite = make_split(df)
num_cols, text_cols, _ = exp_mod.FEATURE_SETS["E0"]

def mats(nc, tc):
    Xtr, v, s = data_mod.build_matrix(df.iloc[itr], nc, tc, fit=True)
    Xte, _, _ = data_mod.build_matrix(df.iloc[ite], nc, tc, v, s, fit=False)
    return Xtr, Xte

configs = [
    ("bai bao: 100 cay, depth 8, sqrt", dict(n_estimators=100, max_depth=8)),
    ("depth 16", dict(n_estimators=100, max_depth=16)),
    ("depth khong gioi han", dict(n_estimators=100, max_depth=None)),
    ("depth 8, max_features=0.3", dict(n_estimators=100, max_depth=8, max_features=0.3)),
    ("depth khong gioi han, 300 cay", dict(n_estimators=300, max_depth=None)),
]
rows = []
for inp, (nc, tc) in {"36 dac trung (so + n-gram)": (num_cols, text_cols)}.items():
    Xtr, Xte = mats(nc, tc)
    for name, p in configs:
        t = time.time()
        m = RandomForestClassifier(random_state=cfg.RANDOM_STATE, n_jobs=-1, **p).fit(Xtr, y[itr])
        pr = m.predict(Xte)
        acc, f1 = accuracy_score(y[ite], pr), f1_score(y[ite], pr)
        print(f"{inp:28s} | {name:32s} | so cot {Xtr.shape[1]:5d} | acc {acc:.4f} f1 {f1:.4f} ({time.time()-t:.0f}s)", flush=True)
        rows.append((inp, name, Xtr.shape[1], round(acc, 4), round(f1, 4)))
pd.DataFrame(rows, columns=["dau_vao", "cau_hinh", "so_cot", "test_acc", "f1"]).to_csv("results/diag_rf.csv", index=False)
print("-> results/diag_rf.csv  (moc bai bao RF/Combined: 0.9599)")
