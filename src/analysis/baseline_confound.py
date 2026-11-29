"""Kiem confound cua baseline dong (19-KET-QUA-DANH-GIA.md muc 4): nhan trung hoan toan voi cach cai
(doc = archive cuc bo, lanh = tai theo ten tu PyPI). Neu bo cac nhom dac trung dinh truc tiep toi
viec tai mang / khai bao dependency ma diem dong van cao thi confound khong giai thich het.
CV trong 270 goi moi, GB, 10 seed x 5 fold. Chay: python -m analysis.baseline_confound"""
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from train import config as cfg
from .analyze_run import metrics

DROP = {
    "day du 22 cot so": [],
    "bo TCP (4 cot)": cfg.TCP_NUM_COLS,
    "bo Install (3 cot dependency)": cfg.INSTALL_NUM_COLS,
    "bo TCP + Install": cfg.TCP_NUM_COLS + cfg.INSTALL_NUM_COLS,
    "bo TCP + Install + Network_Operations + Filetop": cfg.TCP_NUM_COLS + cfg.INSTALL_NUM_COLS
        + ["Network_Operations", "Total_Read_Data_Transfer", "Total_Write_Data_Transfer"],
}
rows = []
for run in ("runA", "runB"):
    d = pd.read_csv(f"results/{run}_dataset.csv"); d = d[d.Level.isin([0, 1])]
    y = d.Level.astype(int).values
    for name, drop in DROP.items():
        cols = [c for c in cfg.NUM_COLS if c not in drop]
        X = d[cols].apply(pd.to_numeric, errors="coerce").fillna(0).values
        ms = []
        for seed in range(10):
            p = cross_val_predict(GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=seed),
                                  X, y, cv=StratifiedKFold(5, shuffle=True, random_state=seed))
            ms.append(metrics(y, p))
        r = {"run": run, "bo_cot": name, "so_cot": len(cols)}
        for k in ("recall", "fpr", "f1"):
            v = np.array([m[k] for m in ms], float); r[k] = round(float(v.mean()), 3); r[k + "_sd"] = round(float(v.std()), 3)
        rows.append(r); print(r, flush=True)
pd.DataFrame(rows).to_csv("results/baseline_confound.csv", index=False)
