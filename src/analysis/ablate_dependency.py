"""Tach bien cho thi nghiem phan chung (17-THREAT-MODEL.md, Phan A muc 6).

Cau hoi: 8 goi doc lat sang "lanh" sau khi them dependency la vi DAC TRUNG DEM DEPENDENCY
(3 cot Install) hay vi KHOI LUONG cai dat (phan con lai)? Hoan doi 2 nhom giua ban goc (PRE,
0 dependency) va ban phan chung (CF, +2 dependency that) cho CUNG 8 goi:

  1. PRE            tat ca tu ban goc
  2. CF             tat ca tu ban phan chung
  3. PRE + dep(CF)  chi 3 cot dependency lay tu CF, con lai giu ban goc   -> "chi dependency" co du lat?
  4. CF + dep(PRE)  chi 3 cot dependency tra ve ban goc, con lai la CF     -> "chi khoi luong" co du lat?

Chay: python -m analysis.ablate_dependency
"""
import sys
import numpy as np
import pandas as pd
from train import config as cfg
from train.score import load_artifact, score

PRE = "results/runB_dataset.csv"
CF = "results/runB_cf_dataset.csv"
DEP = cfg.INSTALL_NUM_COLS


def main():
    cf = pd.read_csv(CF).set_index("Package_Name")
    pre = pd.read_csv(PRE).set_index("Package_Name").loc[cf.index]
    cols = [c for c in cf.columns if c in pre.columns]

    def mix(base, dep_from):
        d = base[cols].copy()
        d[DEP] = dep_from[DEP].values
        d["Level"] = 1
        return d.reset_index()

    conds = {
        "1. PRE (goc, 0 dependency)": mix(pre, pre),
        "2. CF (+2 dependency that)": mix(cf, cf),
        "3. PRE + chi dependency cua CF": mix(pre, cf),
        "4. CF + dependency tra ve cua PRE": mix(cf, pre),
    }
    out = []
    for v in ["E0-clean", "E1", "E2"]:
        art = load_artifact(f"artifacts/pipeline_{v}_GB.pkl")
        print(f"\n=== {v} (dung cot Dependency: {any(c in art['num_cols'] for c in DEP)}) ===")
        for name, df in conds.items():
            s = score(df, art)
            n = int((s["Level_pred"] == 1).sum())
            med = float(np.median(s["proba_malicious"]))
            print(f"  {name:38s} bat {n}/8   proba trung vi = {med:.3f}")
            out.append((v, name, n, med))
    pd.DataFrame(out, columns=["variant", "dieu_kien", "bat_duoc_tren_8", "proba_trung_vi"]).to_csv(
        "results/ablate_dependency.csv", index=False)
    print("\n-> results/ablate_dependency.csv")


if __name__ == "__main__":
    main()


GROUPS = {
    "Direct_Dependency_Count (1 cot)": ["Direct_Dependency_Count"],
    "Install 3 cot": cfg.INSTALL_NUM_COLS,
    "SysCall (6 cot dem)": ["IO_Operations", "File_Operations", "Network_Operations",
                            "Time_Operations", "Security_Operations", "Process_Management_Operations"],
    "Opensnoop (7 cot duong dan)": ["Root_DIR_Installation", "Temporary_DIR_Installation", "Home_DIR_Installation",
                                    "User_Access", "Sys_Access", "Etc_DIR_Installation", "Other_DIR_Installation"],
    "Filetop (2 cot + 3 text)": ["Total_Read_Data_Transfer", "Total_Write_Data_Transfer",
                                 "Read_Processes", "Write_Processes", "File_Access_Processes"],
    "TCP (4 cot + 1 text)": cfg.TCP_NUM_COLS + cfg.TCP_TEXT_COLS,
    "Pattern (10 text)": [f"Pattern_{k}" for k in range(1, 11)],
}


def by_group():
    """Tren nen PRE, thay RIENG TUNG nhom bang gia tri CF -> nhom nao tu lat duoc?"""
    cf = pd.read_csv(CF).set_index("Package_Name")
    pre = pd.read_csv(PRE).set_index("Package_Name").loc[cf.index]
    cols = [c for c in cf.columns if c in pre.columns]
    rows = []
    print("\n\n##### THAY RIENG TUNG NHOM (nen = PRE; so goi con bi bat / 8) #####")
    print(f"{'Nhom doi sang gia tri CF':38s} {'E0-clean':>9s} {'E1':>5s} {'E2':>5s}")
    arts = {v: load_artifact(f"artifacts/pipeline_{v}_GB.pkl") for v in ["E0-clean", "E1", "E2"]}
    for gname, gcols in [("(khong doi gi - PRE)", [])] + list(GROUPS.items()) + [("(doi het - CF)", cols)]:
        d = pre[cols].copy()
        gc = [c for c in gcols if c in cols]
        if gc:
            d[gc] = cf[gc].values
        d["Level"] = 1
        d = d.reset_index()
        res = {v: int((score(d, a)["Level_pred"] == 1).sum()) for v, a in arts.items()}
        print(f"{gname:38s} {res['E0-clean']:>7d}/8 {res['E1']:>3d}/8 {res['E2']:>3d}/8")
        rows.append((gname, res["E0-clean"], res["E1"], res["E2"]))
    pd.DataFrame(rows, columns=["nhom_doi", "E0-clean", "E1", "E2"]).to_csv("results/ablate_by_group.csv", index=False)


if __name__ == "__main__":
    by_group()
