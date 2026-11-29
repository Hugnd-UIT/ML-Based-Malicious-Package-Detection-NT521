"""Huan luyen + danh gia pipeline DySec tai lap tren CSV cua tac gia.

Chay: python -m train.fit_pipeline [--variants ...] [--models ...] [--no-cv] [--svm-fast]

Dac ta day du: ../07-THIET-KE-TRAIN-INFERENCE.md
Checklist kiem chung (07 muc 11, buoc 1-3):
  [1] join 6 CSV -> 14271 dong, nhan 7127/7144           (data.load_joined)
  [2] CountVectorizer tren 10 cot Pattern_* -> 1473 chieu  (data.pattern_only_ngram_dims)
  [3] E0-leak, model RF -> Test Acc doi chieu voi 0.9599   (PAPER_RF_TEST_ACC)
"""

import argparse
import json
import time


def _json_default(o):
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    raise TypeError(f"Object of type {o.__class__.__name__} is not JSON serializable")

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler

from . import config as cfg
from . import data as data_mod
from . import experiments as exp_mod
from . import metrics as metrics_mod
from .models import build_model

ALL_VARIANTS = ["E0-leak", "E0-clean", "E1", "E2", "E4", "E3"]
ALL_MODELS = ["RF", "DT", "GB", "SVM"]


def make_split(df: pd.DataFrame):
    """70/15/15 stratify, random_state=42 (07 muc 5). Tra ve 3 mang vi tri (0..n-1)."""
    y = df[cfg.LABEL].astype(int).values
    idx = np.arange(len(df))
    idx_train, idx_temp = train_test_split(
        idx, test_size=cfg.TEST_SIZE_TEMP, random_state=cfg.RANDOM_STATE, stratify=y)
    idx_val, idx_test = train_test_split(
        idx_temp, test_size=cfg.VAL_SIZE_OF_TEMP, random_state=cfg.RANDOM_STATE,
        stratify=y[idx_temp])
    return idx_train, idx_val, idx_test


def build_e3_feature(df: pd.DataFrame) -> np.ndarray:
    """E0 tam thuong: 1 cot duy nhat = Package_Name ket thuc bang '.tar.gz' (07/09)."""
    return df[cfg.KEY].astype(str).str.endswith(".tar.gz").astype(float).values.reshape(-1, 1)


def run_one(df, variant, model_name, idx_train, idx_val, idx_test,
            svm_fast=False, do_cv=True, cv_folds=5, save_artifact=True):
    y = df[cfg.LABEL].astype(int).values

    if variant == "E3":
        feat = build_e3_feature(df)
        X_tr_raw, X_va_raw, X_te_raw = feat[idx_train], feat[idx_val], feat[idx_test]
        scaler = StandardScaler(with_mean=False).fit(csr_matrix(X_tr_raw))
        X_tr = scaler.transform(csr_matrix(X_tr_raw))
        X_va = scaler.transform(csr_matrix(X_va_raw))
        X_te = scaler.transform(csr_matrix(X_te_raw))
        vectorizer = None
        num_cols, text_cols = [cfg.KEY + ".endswith('.tar.gz')"], []
        model_params_all = cfg.MODEL_PARAMS_PAPER
    else:
        fset_name = exp_mod.VARIANT_FEATURE_SET[variant]
        num_cols, text_cols, _desc = exp_mod.FEATURE_SETS[fset_name]
        fit_scope = exp_mod.VARIANT_FIT_SCOPE[variant]
        model_params_all = exp_mod.VARIANT_MODEL_PARAMS[variant]

        if fit_scope == "all_data":
            X_all, vectorizer, scaler = data_mod.build_matrix(df, num_cols, text_cols, fit=True)
            X_tr, X_va, X_te = X_all[idx_train], X_all[idx_val], X_all[idx_test]
        else:
            X_tr, vectorizer, scaler = data_mod.build_matrix(
                df.iloc[idx_train], num_cols, text_cols, fit=True)
            X_va, _, _ = data_mod.build_matrix(
                df.iloc[idx_val], num_cols, text_cols, vectorizer, scaler, fit=False)
            X_te, _, _ = data_mod.build_matrix(
                df.iloc[idx_test], num_cols, text_cols, vectorizer, scaler, fit=False)

    if model_name not in model_params_all:
        return None   # ví dụ E4 chỉ định nghĩa RF

    y_tr, y_va, y_te = y[idx_train], y[idx_val], y[idx_test]
    params = model_params_all[model_name]

    t0 = time.time()
    model = build_model(model_name, params, svm_fast=svm_fast)

    cv_result = None
    if do_cv:
        cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=cfg.RANDOM_STATE)
        cv_scores = cross_val_score(
            build_model(model_name, params, svm_fast=svm_fast), X_tr, y_tr, cv=cv, scoring="accuracy")
        cv_result = {"mean": float(cv_scores.mean()), "std": float(cv_scores.std()),
                     "folds": cv_scores.tolist()}

    model.fit(X_tr, y_tr)
    fit_time = time.time() - t0

    def _eval(X, y_true):
        pred = model.predict(X)
        proba = model.predict_proba(X)[:, 1] if hasattr(model, "predict_proba") else pred
        return metrics_mod.compute_metrics(y_true, pred, proba)

    train_m = _eval(X_tr, y_tr)
    val_m = _eval(X_va, y_va)
    test_m = _eval(X_te, y_te)

    checks = metrics_mod.consistency_checks(test_m, len(idx_test))
    checks["tp_fn_eq_malicious_in_test"] = {
        "ok": (test_m["TP"] + test_m["FN"]) == int(y_te.sum()),
        "tp_plus_fn": test_m["TP"] + test_m["FN"],
        "malicious_in_test": int(y_te.sum()),
    }

    record = {
        "variant": variant,
        "model": model_name,
        "n_features_raw": len(num_cols) + len(text_cols),
        "n_features_final": int(X_tr.shape[1]),
        "fit_time_sec": round(fit_time, 2),
        "cv": cv_result,
        "train": train_m,
        "val": val_m,
        "test": test_m,
        "checks": checks,
        "n_train": len(idx_train), "n_val": len(idx_val), "n_test": len(idx_test),
    }

    if save_artifact and variant != "E3":
        art_path = cfg.ARTIFACT_DIR / f"pipeline_{variant}_{model_name}.pkl"
        joblib.dump({
            "vectorizer": vectorizer,
            "scaler": scaler,
            "model": model,
            "num_cols": num_cols,
            "text_cols": text_cols,
            "n_features": int(X_tr.shape[1]),
            "config": {
                "scaler": "StandardScaler(with_mean=False)",
                "ngram_range": cfg.NGRAM_RANGE,
                "split": "70/15/15, random_state=42, stratify",
                "cv": f"{cv_folds}-fold stratified" if do_cv else "khong chay",
                "model_params": params,
                "fit_scope": exp_mod.VARIANT_FIT_SCOPE.get(variant, "train_only"),
                "variant": variant,
            },
        }, art_path)
        record["artifact"] = str(art_path.name)

    return record


def main():
    ap = argparse.ArgumentParser(description="Train + danh gia pipeline DySec tai lap")
    ap.add_argument("--variants", default="E0-leak,E0-clean",
                     help=f"danh sach, cach nhau boi dau phay. Chon tu: {ALL_VARIANTS}")
    ap.add_argument("--models", default="RF,DT,GB",
                     help=f"danh sach, cach nhau boi dau phay. Chon tu: {ALL_MODELS}")
    ap.add_argument("--no-cv", action="store_true", help="bo qua 5-fold CV (chay nhanh hon)")
    ap.add_argument("--cv-folds", type=int, default=5)
    ap.add_argument("--svm-fast", action="store_true",
                     help="dung LinearSVC+Calibrated thay SVC(kernel='linear') - deviation, nhanh hon nhieu")
    ap.add_argument("--no-artifact", action="store_true", help="khong luu file .pkl")
    args = ap.parse_args()

    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    for v in variants:
        assert v in ALL_VARIANTS, f"Variant khong ro: {v}"
    for m in models:
        assert m in ALL_MODELS, f"Model khong ro: {m}"

    print(f"[1/4] Doc + ghep 6 CSV goc tu {cfg.DATA_DIR} ...")
    df = data_mod.load_joined().reset_index(drop=True)
    print(f"      OK - {len(df)} dong, nhan = {df[cfg.LABEL].astype(int).value_counts().to_dict()}")

    print("[2/4] Kiem chung so chieu n-gram tren 10 cot Pattern_* ...")
    dims = data_mod.pattern_only_ngram_dims()
    status = "OK" if dims == cfg.EXPECTED_PATTERN_NGRAM_DIMS else "LECH"
    print(f"      {status} - do duoc {dims}, ky vong {cfg.EXPECTED_PATTERN_NGRAM_DIMS}")

    idx_train, idx_val, idx_test = make_split(df)
    print(f"[3/4] Chia 70/15/15: train={len(idx_train)} val={len(idx_val)} test={len(idx_test)}")

    print(f"[4/4] Chay thi nghiem: variants={variants} models={models} "
          f"cv={'khong' if args.no_cv else args.cv_folds}")

    all_records = []
    for variant in variants:
        for model_name in models:
            print(f"  -> {variant} / {model_name} ...", end=" ", flush=True)
            t0 = time.time()
            rec = run_one(df, variant, model_name, idx_train, idx_val, idx_test,
                          svm_fast=args.svm_fast, do_cv=not args.no_cv,
                          cv_folds=args.cv_folds, save_artifact=not args.no_artifact)
            if rec is None:
                print("bo qua (model khong dinh nghia cho variant nay)")
                continue
            dt = time.time() - t0
            print(f"xong ({dt:.1f}s) - Test Acc={rec['test']['accuracy']:.4f}")
            all_records.append(rec)

    out_json = cfg.RESULTS_DIR / "results.json"
    existing = []
    if out_json.exists():
        existing = json.loads(out_json.read_text(encoding="utf-8"))
    existing.extend(all_records)
    out_json.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False, default=_json_default),
        encoding="utf-8")

    rows = []
    for r in all_records:
        rows.append({
            "variant": r["variant"], "model": r["model"],
            "n_features_raw": r["n_features_raw"], "n_features_final": r["n_features_final"],
            "train_acc": r["train"]["accuracy"], "val_acc": r["val"]["accuracy"],
            "test_acc": r["test"]["accuracy"],
            "precision_w": r["test"]["precision_weighted"], "recall_w": r["test"]["recall_weighted"],
            "f1_w": r["test"]["f1_weighted"], "roc_auc": r["test"]["roc_auc"],
            "kappa": r["test"]["cohen_kappa"],
            "TP": r["test"]["TP"], "TN": r["test"]["TN"], "FP": r["test"]["FP"], "FN": r["test"]["FN"],
            "cv_mean": r["cv"]["mean"] if r["cv"] else None,
            "cv_std": r["cv"]["std"] if r["cv"] else None,
            "fit_time_sec": r["fit_time_sec"],
        })
    out_csv = cfg.RESULTS_DIR / "results.csv"
    new_df = pd.DataFrame(rows)
    if out_csv.exists():
        old_df = pd.read_csv(out_csv)
        new_df = pd.concat([old_df, new_df], ignore_index=True)
    new_df.to_csv(out_csv, index=False)

    print(f"\nDa ghi: {out_csv}")
    print(f"Da ghi: {out_json}")
    if not args.no_artifact:
        print(f"Artifact (.pkl) trong: {cfg.ARTIFACT_DIR}")


if __name__ == "__main__":
    main()
