"""Gan the (tag) cho tung goi de phan tang ket qua (YC_R49: typosquatting, hanh vi cai dat,
truy cap file/mang, benign co install hook, family).

Cac the la HEURISTIC tu dong, khong phai nhan tay. Bao cao phai noi ro dieu nay.
  t_typosquat   : ten cach ten 1 goi top-N dung <= 2 phep sua (ky tu >= 6)
  t_combosquat  : ten = <ten goi top> + '-' + them / nguoc lai (vd requests-pro)
  family_proxy  : cum ten (5 ky tu dau cua ten da chuan hoa) - "family" xap xi, KHONG phai
                  ten ho ma doc that (registry khong cong bo ho)
  b_*           : hanh vi cai dat do tu log tho (cai dat ok/loi, co TCP, co dependency, muc truy cap file)
"""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ARCHIVE_EXTS = (".tar.gz", ".tgz", ".zip", ".whl", ".tar.bz2")


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def strip_pkg(name: str) -> str:
    """'aaiohttp-0.1.tar.gz' -> 'aaiohttp' ; 'cowsay' -> 'cowsay'."""
    n = name
    for e in ARCHIVE_EXTS:
        if n.endswith(e):
            n = n[: -len(e)]
            break
    if "-" in n and n.rsplit("-", 1)[1][:1].isdigit():
        n = n.rsplit("-", 1)[0]
    return norm(n)


def edit_distance(a: str, b: str, cap: int = 3) -> int:
    """Levenshtein co chan tren (tra ve cap+1 neu > cap)."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def load_top_names(path, top_n=5000):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return [norm(r["project"]) for r in d["rows"][:top_n]]


def typosquat_tags(pkg_name: str, top_names, top_set):
    me = strip_pkg(pkg_name)
    best, best_d = "", 99
    for t in top_names:
        if t == me or len(t) < 6:
            continue
        d = edit_distance(me, t, cap=2)
        if d < best_d:
            best, best_d = t, d
            if d == 1:
                break
    typo = int(best_d <= 2 and len(me) >= 6)
    combo, combo_t = 0, ""
    for t in top_names:
        if len(t) >= 5 and t != me and (me.startswith(t + "-") or me.endswith("-" + t)):
            combo, combo_t = 1, t
            break
    return {"t_typosquat": typo, "t_typosquat_target": best if typo else "",
            "t_combosquat": combo, "t_combosquat_target": combo_t}


def add_tags(df: pd.DataFrame, top_names, static: pd.DataFrame = None) -> pd.DataFrame:
    """df: dataset do build_dataset tao (co Package_Name, Level, cac cot feature)."""
    df = df.copy()
    top_set = set(top_names)
    tags = [typosquat_tags(p, top_names, top_set) for p in df["Package_Name"]]
    df = pd.concat([df.reset_index(drop=True), pd.DataFrame(tags)], axis=1)
    df["pkg_clean"] = [strip_pkg(p) for p in df["Package_Name"]]
    df["family_proxy"] = df["pkg_clean"].str[:5]

    if static is not None and len(static):
        s = static.drop_duplicates("package").set_index("package")
        keep = [c for c in s.columns if c.startswith(("s_", "t_")) and c != "s_error"]
        for c in keep:
            df[c] = df["Package_Name"].map(s[c])
            if c.startswith("t_"):
                df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    for c in ("t_install_hook", "t_import_time_code"):
        if c not in df.columns:
            df[c] = pd.array([pd.NA] * len(df), dtype="Int64")   # khong co du lieu tinh -> de trong, khong bia

    status = df.get("install_status", pd.Series([""] * len(df))).fillna("")
    df["b_install_outcome"] = np.where(status == "success", "success",
                                       np.where(status == "", "unknown", "not_success"))
    df["b_install_status"] = status
    df["b_net"] = (pd.to_numeric(df.get("Total_Entries", 0), errors="coerce").fillna(0) > 0).astype(int)
    df["b_deps"] = (pd.to_numeric(df.get("Direct_Dependency_Count", 0), errors="coerce").fillna(0) > 0).astype(int)
    paths = pd.to_numeric(df.get("Total_Paths", 0), errors="coerce").fillna(0)
    q1, q2 = paths.quantile([1 / 3, 2 / 3]).tolist()
    df["b_file_access"] = np.where(paths <= q1, "thap", np.where(paths <= q2, "vua", "cao"))
    return df
