"""Luu thanh FILE cac con so trong bao cao truoc day chi tinh ad hoc (de truy vet duoc, rubric 5):
  results/train_dependency_stats.csv   Direct_Dependency_Count trong 14.271 goi huan luyen cua tac gia (1/7.127 vs 3.597/7.144)
  results/os_effect.csv                tac dong he dieu hanh: McNemar A vs B tren goi cai thanh cong o ca hai run
  results/os_zero_out.csv              dat tung nhom dac trung ve 0 tren goi lanh Run A (E0-clean): nhom nao giu mo hinh on dinh
  results/phan_chung_8_goi.csv         8 goi phan chung: truoc/sau (proba, syscall, dependency)
Cac con so da duoc ghi trong 19/20/18 .md; script DUNG (assert) neu ra so khac bao cao.
Chay: python -m analysis.evidence_numbers
"""
from math import comb

import numpy as np
import pandas as pd

from train import config as cfg, data as data_mod
from train.score import load_artifact, score
import analysis.ablate_dependency as ab

RES = cfg.ROOT / "results"


def mcnemar_p(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def train_deps():
    df = data_mod.load_joined()
    v = pd.to_numeric(df["Direct_Dependency_Count"], errors="coerce")
    mal = df[cfg.LABEL] == "1"
    rows = []
    for name, m in (("độc", mal), ("lành", ~mal)):
        n = int(m.sum()); k = int((v[m] > 0).sum())
        rows.append(dict(lop=name, n=n, co_direct_dependency=k, ty_le=round(k / n, 5)))
    out = pd.DataFrame(rows)
    out.to_csv(RES / "train_dependency_stats.csv", index=False, encoding="utf-8-sig")
    print(out.to_string(index=False))
    assert (out.loc[0, "n"], out.loc[0, "co_direct_dependency"]) == (7127, 1), "khac bao cao: 1/7.127"
    assert (out.loc[1, "n"], out.loc[1, "co_direct_dependency"]) == (7144, 3597), "khac bao cao: 3.597/7.144"


def os_effect():
    rows = []
    for v in ("E0-clean", "E1", "E2"):
        a = pd.read_csv(RES / f"runA_scored_{v}.csv").set_index("Package_Name")
        b = pd.read_csv(RES / f"runB_scored_{v}.csv").set_index("Package_Name")
        for cls, name in ((1, "độc"), (0, "lành")):
            ids = [p for p in a.index if p in b.index and a.loc[p, "Level_true"] == cls
                   and a.loc[p, "install_status"] == "success" and b.loc[p, "install_status"] == "success"]
            pa, pb = a.loc[ids, "Level_pred"], b.loc[ids, "Level_pred"]
            x, y = int(((pa == 1) & (pb == 0)).sum()), int(((pa == 0) & (pb == 1)).sum())
            dp = (a.loc[ids, "proba_malicious"] - b.loc[ids, "proba_malicious"]).abs()
            rows.append(dict(bien_the=v, lop=name, n=len(ids), chi_A_doan_doc=x, chi_B_doan_doc=y,
                             mcnemar_p=mcnemar_p(x, y), dp_trung_vi=round(float(dp.median()), 4)))
    out = pd.DataFrame(rows)
    out.to_csv(RES / "os_effect.csv", index=False, encoding="utf-8-sig")
    print(out.to_string(index=False))
    g = out.set_index(["bien_the", "lop"])
    assert (g.loc[("E1", "lành"), "chi_A_doan_doc"], g.loc[("E1", "lành"), "n"]) == (85, 111), "khac bao cao E1 lanh"
    assert g.loc[("E2", "lành"), "chi_A_doan_doc"] == 71, "khac bao cao E2 lanh"
    assert g.loc[("E0-clean", "lành"), "chi_A_doan_doc"] == 0 and g.loc[("E0-clean", "độc"), "chi_A_doan_doc"] == 0


def zero_out():
    A = pd.read_csv(RES / "runA_dataset.csv").set_index("Package_Name")
    B = pd.read_csv(RES / "runB_dataset.csv").set_index("Package_Name")
    ok = [p for p in A.index if p in B.index and A.loc[p, "Level"] == 0
          and A.loc[p, "install_status"] == "success" and B.loc[p, "install_status"] == "success"]
    cols = [c for c in A.columns if c in B.columns]
    art = load_artifact(str(RES.parent / "artifacts" / "pipeline_E0-clean_GB.pkl"))
    groups = {"không đổi": [], "TCP (5 cột)": ab.GROUPS["TCP (4 cot + 1 text)"],
              "Install (3 cột dependency)": ab.GROUPS["Install 3 cot"],
              "Install + TCP": ab.GROUPS["Install 3 cot"] + ab.GROUPS["TCP (4 cot + 1 text)"]}
    rows = []
    for name, gc in groups.items():
        d = A.loc[ok, cols].copy()
        for c in gc:
            if c in d.columns:
                d[c] = 0 if pd.api.types.is_numeric_dtype(d[c]) else ""
        d["Level"] = 0
        n = int((score(d.reset_index(), art)["Level_pred"] == 1).sum())
        rows.append(dict(nhom_dat_ve_0=name, goi_lanh_bi_doan_nham=n, tren=len(ok)))
    out = pd.DataFrame(rows)
    out.to_csv(RES / "os_zero_out.csv", index=False, encoding="utf-8-sig")
    print(out.to_string(index=False))
    g = out.set_index("nhom_dat_ve_0").goi_lanh_bi_doan_nham
    assert (g["không đổi"], g["TCP (5 cột)"], g["Install (3 cột dependency)"]) == (0, 0, 94), "khac bao cao 94/111"


def phan_chung():
    pre = pd.read_csv(RES / "runB_dataset.csv").set_index("Package_Name")
    post = pd.read_csv(RES / "runB_cf_dataset.csv").set_index("Package_Name")
    sp = pd.read_csv(RES / "runB_scored_E0-clean.csv").set_index("Package_Name")
    sq = pd.read_csv(RES / "runB_cf_scored_E0-clean.csv").set_index("Package_Name")
    ids = post.index.tolist()
    out = pd.DataFrame({
        "goi": ids,
        "dependency_truoc": pre.loc[ids, "Direct_Dependency_Count"].values, "dependency_sau": post.loc[ids, "Direct_Dependency_Count"].values,
        "syscall_truoc": pre.loc[ids, "Total_System_Calls"].values, "syscall_sau": post.loc[ids, "Total_System_Calls"].values,
        "proba_truoc": sp.loc[ids, "proba_malicious"].round(4).values, "proba_sau": sq.loc[ids, "proba_malicious"].round(4).values,
        "nhan_truoc": np.where(sp.loc[ids, "Level_pred"] == 1, "độc", "lành"),
        "nhan_sau": np.where(sq.loc[ids, "Level_pred"] == 1, "độc", "lành"),
    })
    out.to_csv(RES / "phan_chung_8_goi.csv", index=False, encoding="utf-8-sig")
    print(out.to_string(index=False))
    print("syscall trung vi truoc/sau:", out.syscall_truoc.median(), out.syscall_sau.median())
    assert len(out) == 8 and (out.nhan_truoc == "độc").all() and (out.nhan_sau == "lành").all(), "khac bao cao 8/8"


if __name__ == "__main__":
    train_deps(); print(); os_effect(); print(); zero_out(); print(); phan_chung()
    print("\nTat ca so lieu khop bao cao.")
