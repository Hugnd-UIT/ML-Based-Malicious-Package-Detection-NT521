"""Chaam diem goi moi (RQ3) bang artifact da train. Dac ta: ../07-THIET-KE-TRAIN-INFERENCE.md muc 7.

Input mong doi: 1 CSV co it nhat 36 cot can thiet (NUM_COLS + TEXT_COLS cua
artifact) + cot Package_Name. Cot Level la TUY CHON (co thi so sanh Level_true
vs Level_pred). Day la schema "78 feature thong raw" o 06-THIET-KE-EXTRACTOR.md
muc 3 - extractor thuc te (file 06) se sinh ra file nay, hien chua co nen
script duoc kiem bang --self-test (lay mau tu chinh CSV tac gia).

Chay:
    python -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --input log_moi.csv
    python -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --self-test 50
"""

import argparse

import joblib
import numpy as np
import pandas as pd

from . import config as cfg
from . import data as data_mod
from .fit_pipeline import make_split


def load_artifact(path):
    art = joblib.load(path)
    for key in ("vectorizer", "scaler", "model", "num_cols", "text_cols", "n_features"):
        if key not in art:
            raise ValueError(f"Artifact thieu key '{key}' - khong the cham diem")
    return art


def prepare_input_df(df: pd.DataFrame, num_cols, text_cols):
    """Dien gia tri thieu theo quy uoc 06/07: cot so -> 0, cot text -> ''.
    Tra ve (df_clean, partial_flags) - partial_flags[i] = True neu dong i
    thieu it nhat 1 trong 36 cot can thiet (ca nhom)."""
    df = df.copy()
    missing_cols = [c for c in num_cols + text_cols if c not in df.columns]
    for c in missing_cols:
        df[c] = 0 if c in num_cols else ""

    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    for c in text_cols:
        df[c] = df[c].fillna("").astype(str)

    # danh dau dong nao von thieu cot (truoc khi dien) de bao cao partial=True
    was_missing = pd.Series(False, index=df.index)
    if missing_cols:
        was_missing[:] = True   # ca cot thieu toan bo -> moi dong deu partial

    return df, was_missing, missing_cols


def score(df_raw: pd.DataFrame, art: dict) -> pd.DataFrame:
    num_cols, text_cols = art["num_cols"], art["text_cols"]

    if cfg.KEY not in df_raw.columns:
        raise ValueError(f"Input thieu cot khoa '{cfg.KEY}'")

    df_clean, partial, missing_cols = prepare_input_df(df_raw, num_cols, text_cols)

    X, _, _ = data_mod.build_matrix(
        df_clean, num_cols, text_cols, art["vectorizer"], art["scaler"], fit=False)

    # chot chan 07 muc 7.2
    assert X.shape[1] == art["n_features"], (
        f"So chieu lech: {X.shape[1]} vs {art['n_features']} - vectorizer bi fit lai?")
    assert art["text_cols"] == text_cols, "Thu tu cot text khac luc train!"

    proba = art["model"].predict_proba(X)[:, 1]
    pred = (proba >= 0.5).astype(int)

    out = pd.DataFrame({
        cfg.KEY: df_raw[cfg.KEY].values,
        "Level_pred": pred,
        "proba_malicious": proba,
        "partial": partial.values,
    })
    if cfg.LABEL in df_raw.columns:
        out.insert(1, "Level_true", pd.to_numeric(df_raw[cfg.LABEL], errors="coerce").astype("Int64"))

    for passthrough in ("install_status", "attempt", "vm", "os_release", "python", "pip"):
        if passthrough in df_raw.columns:
            out[passthrough] = df_raw[passthrough].values

    if missing_cols:
        print(f"[canh bao] input thieu hoan toan {len(missing_cols)} cot, da dien 0/'':")
        print(f"           {missing_cols}")

    return out


def self_test(art: dict, n: int, seed: int = 0):
    """Lay n dong NGAU NHIEN tu tap TEST (15%) cua chinh du lieu tac gia -
    nhung CHUA TUNG duoc dung de fit vectorizer/scaler (vi artifact la
    train_only, tru ban E0-leak). Day la cach kiem chung score() ma khong
    can doi extractor thuc."""
    df = data_mod.load_joined().reset_index(drop=True)
    idx_train, idx_val, idx_test = make_split(df)
    rng = np.random.RandomState(seed)
    pick = rng.choice(idx_test, size=min(n, len(idx_test)), replace=False)
    sample = df.iloc[pick].reset_index(drop=True)

    out = score(sample, art)
    if "Level_true" in out.columns:
        acc = (out["Level_true"] == out["Level_pred"]).mean()
        print(f"Self-test tren {len(out)} dong rut tu tap test thuc: accuracy = {acc:.4f}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Cham diem goi moi bang artifact da train")
    ap.add_argument("--artifact", required=True, help="duong dan file .pkl")
    ap.add_argument("--input", help="CSV dau vao (schema 78 cot tho / 36 cot can thiet)")
    ap.add_argument("--self-test", type=int, default=None,
                     help="thay vi --input, lay N dong ngau nhien tu tap test thuc de kiem chung")
    ap.add_argument("--output", default=None, help="CSV ket qua (mac dinh: results/scored.csv)")
    args = ap.parse_args()

    art = load_artifact(args.artifact)
    print(f"Artifact: {args.artifact}")
    print(f"  variant={art['config'].get('variant')} model={type(art['model']).__name__} "
          f"n_features={art['n_features']} fit_scope={art['config'].get('fit_scope')}")

    if args.self_test is not None:
        out = self_test(art, args.self_test)
    elif args.input:
        df_raw = pd.read_csv(args.input, dtype=str)
        out = score(df_raw, art)
    else:
        raise SystemExit("Can --input <csv> hoac --self-test <N>")

    out_path = args.output or str(cfg.RESULTS_DIR / "scored.csv")
    out.to_csv(out_path, index=False)
    print(f"Da ghi: {out_path}")
    print(out.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
