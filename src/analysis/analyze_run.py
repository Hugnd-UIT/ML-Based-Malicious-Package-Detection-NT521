"""Phan tich sau Run A theo YC_R49: metric + khoang tin cay, phan tang, error taxonomy,
latency/chi phi, hanh vi tri hoan. Doc output cua build_dataset + train.score + static_scan.

Chay (host, venv-score):
    python -m analysis.analyze_run \
        --dataset results/runA_dataset.csv --scores results/runA_E0.csv \
        --static ../runs/static_malicious.csv ../runs/static_benign.csv \
        --live-scores ../runs/runA_malicious/live_scores.csv ../runs/runA_benign/live_scores.csv \
        --out-dir results/runA_analysis

Quy uoc: goi DOC la lop duong (positive). Recall = TP/(TP+FN) tren goi doc,
FPR = FP/(FP+TN) tren goi lanh. KHI so goi trong 1 tang < 10, cot CI rat rong: doc kem N.
Cac the va nhom loi la HEURISTIC tu dong (xem analysis/tags.py), can nguoi doc lai FN/FP.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .tags import add_tags, load_top_names

DEFAULT_TOP = Path(__file__).resolve().parent.parent / "selection" / "cache" / "top_pypi_packages.json"
STRATA = ["t_typosquat", "t_combosquat", "t_install_hook", "t_import_time_code",
          "b_install_outcome", "b_install_status", "b_net", "b_deps", "b_file_access"]


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def confusion(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return (int(((y == 1) & (p == 1)).sum()), int(((y == 0) & (p == 0)).sum()),
            int(((y == 0) & (p == 1)).sum()), int(((y == 1) & (p == 0)).sum()))   # TP TN FP FN


def metrics(y, p):
    tp, tn, fp, fn = confusion(y, p)
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) and not math.isnan(prec + rec) else float("nan")
    fpr = fp / (fp + tn) if fp + tn else float("nan")
    acc = (tp + tn) / max(1, tp + tn + fp + fn)
    return {"TP": tp, "TN": tn, "FP": fp, "FN": fn, "precision": prec, "recall": rec,
            "f1": f1, "fpr": fpr, "accuracy": acc}


def bootstrap(y, p, n_boot=2000, seed=42):
    rng = np.random.default_rng(seed)
    y, p = np.asarray(y), np.asarray(p)
    out = {k: [] for k in ("precision", "recall", "f1", "fpr", "accuracy")}
    for _ in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        m = metrics(y[i], p[i])
        for k in out:
            out[k].append(m[k])
    return {k: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))] for k, v in out.items()}


def stratum_table(df):
    rows = []
    for col in STRATA:
        if col not in df.columns or df[col].isna().all():
            continue
        for val, g in df.groupby(col, dropna=True):
            mal, ben = g[g["Level"] == 1], g[g["Level"] == 0]
            r = {"tang": col, "gia_tri": val, "N": len(g), "N_doc": len(mal), "N_lanh": len(ben)}
            if len(mal):
                k = int((mal["pred"] == 1).sum())
                lo, hi = wilson(k, len(mal))
                r.update(recall=k / len(mal), recall_lo=lo, recall_hi=hi, FN=len(mal) - k)
            if len(ben):
                k = int((ben["pred"] == 1).sum())
                lo, hi = wilson(k, len(ben))
                r.update(fpr=k / len(ben), fpr_lo=lo, fpr_hi=hi, FP=k)
            rows.append(r)
    return pd.DataFrame(rows)


def _is(r, key, val):
    """So sanh an toan: cot tinh (t_*) la pd.NA khi goi khong co du lieu quet tinh -> coi la KHONG khop
    (truoc day 'NA == 0' nem TypeError, chuong trinh sap khi chua co file static)."""
    v = r.get(key)
    return (not pd.isna(v)) and v == val


def classify_error(r) -> str:
    """Phan loai TU DONG de nguoi doc co diem bat dau. Khong thay the doc tay log."""
    if r["Level"] == 1 and r["pred"] == 0:      # FN
        if r["b_install_outcome"] != "success":
            return "FN-A cai dat khong thanh cong -> trace khong co hanh vi cai dat"
        # Xet DEPENDENCY truoc hook: tren ca Run A va Run B, 100% FN cai thanh cong deu co
        # dependency that; thi nghiem phan chung (16 muc 4.3) chung minh day la nguyen nhan.
        # Truoc day cac goi nay roi vao FN-B/C/D theo hook va bi dien giai sai la "payload
        # khong kich hoat luc cai".
        dep = pd.to_numeric(r.get("Direct_Dependency_Count"), errors="coerce")
        if pd.notna(dep) and dep > 0:
            return "FN-E co dependency that -> duong tat 'co dependency => lanh' cua model"
        if _is(r, "t_install_hook", 0) and _is(r, "t_import_time_code", 1):
            return "FN-B ma chay luc import, khong o setup (install-time khong thay)"
        if _is(r, "t_install_hook", 0):
            return "FN-C khong co install hook tinh + cai ok (payload khong kich hoat luc cai?)"
        return "FN-D co hook, cai ok nhung model bo sot (gioi han model/dac trung)"
    if r["Level"] == 0 and r["pred"] == 1:      # FP
        if _is(r, "t_install_hook", 1):
            return "FP-A goi lanh co install hook / chay lenh luc cai"
        if r["b_install_outcome"] != "success":
            return "FP-B cai that bai/timeout, log bat thuong"
        if r["b_deps"] == 1 and r["b_net"] == 1:
            return "FP-C goi lanh keo dependency + mang (giong workload doc)"
        return "FP-D khac (can doc tay)"
    return ""


def latency_summary(paths, dataset):
    out = {}
    frames = [pd.read_csv(p) for p in paths if Path(p).exists()]
    if frames:
        live = pd.concat(frames, ignore_index=True)
        for c in ("t_extract_ms", "t_predict_ms"):
            if c in live.columns:
                v = pd.to_numeric(live[c], errors="coerce").dropna()
                if len(v):
                    out[c] = {"n": int(len(v)), "mean": float(v.mean()), "median": float(v.median()),
                              "p95": float(v.quantile(0.95)), "max": float(v.max())}
    if "m_duration_s" in dataset.columns:
        d = pd.to_numeric(dataset["m_duration_s"], errors="coerce").dropna()
        att = pd.to_numeric(dataset.get("m_attempt", 1), errors="coerce").fillna(1)
        out["thu_trace"] = {"goi": int(len(d)), "tong_gio_VM": float(d.sum() / 3600),
                            "trung_binh_giay_moi_goi": float(d.mean()), "so_lan_thu_lai": int((att > 1).sum())}
    return out


def fmt(x, pct=True):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x * 100:.1f}%" if pct else f"{x:.3f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--static", nargs="*", default=[])
    ap.add_argument("--live-scores", nargs="*", default=[])
    ap.add_argument("--top", default=str(DEFAULT_TOP))
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--label", default="Run A", help="ten lan chay in vao tieu de bao cao (vd 'Run B')")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ds = pd.read_csv(args.dataset)
    sc = pd.read_csv(args.scores)[["Package_Name", "Level_pred", "proba_malicious"]]
    sc = sc.rename(columns={"Level_pred": "pred"})
    df = ds.merge(sc, on="Package_Name", how="inner")
    df = df[df["Level"].isin([0, 1])].copy()
    df["Level"] = df["Level"].astype(int)
    static = pd.concat([pd.read_csv(p) for p in args.static if Path(p).exists()], ignore_index=True) \
        if args.static else None
    df = add_tags(df, load_top_names(args.top), static)

    m = metrics(df["Level"], df["pred"])
    ci = bootstrap(df["Level"], df["pred"], seed=args.seed)
    tp, tn, fp, fn = m["TP"], m["TN"], m["FP"], m["FN"]
    m["recall_wilson"] = list(wilson(tp, tp + fn))
    m["fpr_wilson"] = list(wilson(fp, fp + tn))
    m["bootstrap_95ci"] = ci
    m["n"] = len(df)

    strata = stratum_table(df)
    strata.to_csv(out_dir / "strata.csv", index=False)

    df["error_type"] = df.apply(classify_error, axis=1)
    keep = ["Package_Name", "Level", "pred", "proba_malicious", "error_type", "b_install_status",
            "Total_System_Calls", "Total_Paths", "Total_Entries", "Direct_Dependency_Count",
            "t_typosquat", "t_typosquat_target", "t_combosquat", "t_install_hook", "t_import_time_code",
            "family_proxy"]
    errs = df[df["error_type"] != ""][[c for c in keep if c in df.columns]]
    errs.to_csv(out_dir / "errors.csv", index=False)
    tax = errs["error_type"].value_counts()

    lat = latency_summary(args.live_scores, df)
    df.to_csv(out_dir / "tagged_dataset.csv", index=False)
    (out_dir / "metrics.json").write_text(json.dumps({"metrics": m, "latency": lat}, indent=2,
                                                     ensure_ascii=False, default=float), encoding="utf-8")

    L = [f"# Phan tich {args.label} (N = {m['n']}: {int((df['Level']==1).sum())} doc, {int((df['Level']==0).sum())} lanh)", "",
         "Goi doc = lop duong. CI: Wilson 95% (recall, FPR) va bootstrap 2000 lan, seed "
         f"{args.seed} (cac so con lai).", "",
         "## 1. Ket qua chung", "",
         "| | TP | FN | FP | TN |", "|---|---|---|---|---|",
         f"| so goi | {tp} | {fn} | {fp} | {tn} |", "",
         "| metric | gia tri | CI 95% |", "|---|---|---|",
         f"| Recall | {fmt(m['recall'])} | {fmt(m['recall_wilson'][0])} - {fmt(m['recall_wilson'][1])} |",
         f"| FPR | {fmt(m['fpr'])} | {fmt(m['fpr_wilson'][0])} - {fmt(m['fpr_wilson'][1])} |",
         f"| Precision | {fmt(m['precision'])} | {fmt(ci['precision'][0])} - {fmt(ci['precision'][1])} |",
         f"| F1 | {fmt(m['f1'])} | {fmt(ci['f1'][0])} - {fmt(ci['f1'][1])} |",
         f"| Accuracy | {fmt(m['accuracy'])} | {fmt(ci['accuracy'][0])} - {fmt(ci['accuracy'][1])} |", ""]
    L += ["## 2. Phan tang (chi doc kem N, tang < 10 goi chua du tin cay)", "",
          "| tang | gia tri | N doc | recall | N lanh | FPR |", "|---|---|---|---|---|---|"]
    for _, r in strata.iterrows():
        rc = f"{fmt(r.get('recall'))} ({fmt(r.get('recall_lo'))}-{fmt(r.get('recall_hi'))})" if r["N_doc"] else "-"
        fp_ = f"{fmt(r.get('fpr'))} ({fmt(r.get('fpr_lo'))}-{fmt(r.get('fpr_hi'))})" if r["N_lanh"] else "-"
        L.append(f"| {r['tang']} | {r['gia_tri']} | {r['N_doc']} | {rc} | {r['N_lanh']} | {fp_} |")
    L += ["", "## 3. Phan loai loi (tu dong, can doc tay xac nhan)", ""]
    L += [f"- {k}: {v}" for k, v in tax.items()] or ["- (khong co loi)"]
    L += ["", "Chi tiet tung goi: `errors.csv`. Day la phan loai tu dong. Neu co goi roi vao FN-B/C/D (theo install hook tinh) "
          "thi phai doc tay log truoc khi dien giai: do khong phai bang chung rang payload khong kich hoat luc cai.", ""]
    L += ["## 4. Latency va chi phi", "", "```", json.dumps(lat, indent=2, ensure_ascii=False), "```", ""]
    (out_dir / "REPORT.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    print(f"\n-> {out_dir}/ (REPORT.md, metrics.json, strata.csv, errors.csv, tagged_dataset.csv)")


if __name__ == "__main__":
    main()
