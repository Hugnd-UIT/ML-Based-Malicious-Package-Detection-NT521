"""Doc + ghep 6 CSV cua tac gia, dung ma tran dac trung 36 cot.

Tuong ung 07-THIET-KE-TRAIN-INFERENCE.md muc 4.
"""

import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import StandardScaler

from . import config as cfg


def load_joined() -> pd.DataFrame:
    """Doc + merge 6 CSV theo Package_Name. Tra ve DataFrame 14271 dong."""
    df = None
    for g in cfg.FILE_GROUPS:
        path = cfg.DATA_DIR / f"QUT-DV25_{g}_Traces" / f"QUT-DV25_{g}_Traces.csv"
        d = pd.read_csv(path, dtype=str)
        d[cfg.KEY] = d[cfg.KEY].replace(cfg.NAME_FIXES)   # xem config.NAME_FIXES
        if df is not None:
            d = d.drop(columns=[cfg.LABEL])   # giu Level tu file dau tien
        df = d if df is None else df.merge(d, on=cfg.KEY, how="inner")

    assert len(df) == cfg.EXPECTED_ROWS, f"So dong sau join = {len(df)}, ky vong {cfg.EXPECTED_ROWS}"

    label_counts = df[cfg.LABEL].astype(int).value_counts().to_dict()
    assert label_counts == cfg.EXPECTED_LABEL_COUNTS, (
        f"Phan bo nhan le: {label_counts}, ky vong {cfg.EXPECTED_LABEL_COUNTS}"
    )
    return df


def select_columns(df: pd.DataFrame, num_cols, text_cols) -> pd.DataFrame:
    """Giu lai cac cot can dung + Package_Name + Level."""
    keep = [cfg.KEY] + list(num_cols) + list(text_cols) + [cfg.LABEL]
    return df[keep].copy()


def build_matrix(df: pd.DataFrame, num_cols, text_cols,
                  vectorizer: CountVectorizer = None,
                  scaler: StandardScaler = None,
                  fit: bool = False):
    """Bien doi DataFrame -> ma tran thua X, theo dung thu tu:
    cot SO truoc, n-gram sau (hstack([numerical, categorical_ngrams])).

    fit=True  : fit vectorizer + scaler MOI (dung luc train)
    fit=False : chi transform() voi vectorizer/scaler da fit (dung luc chon mo hinh / inference)
    """
    if text_cols:
        text = df[text_cols].fillna("").astype(str).agg(" ".join, axis=1)
    else:
        text = pd.Series([""] * len(df), index=df.index)

    num = df[num_cols].apply(pd.to_numeric, errors="coerce").fillna(0).astype(float) \
        if num_cols else pd.DataFrame(index=df.index)

    if fit:
        vectorizer = CountVectorizer(ngram_range=cfg.NGRAM_RANGE)
        Xt = vectorizer.fit_transform(text)
    else:
        if vectorizer is None:
            raise ValueError("fit=False nhung khong co vectorizer da fit")
        Xt = vectorizer.transform(text)

    if num_cols:
        X = hstack([csr_matrix(num.values), Xt]).tocsr()
    else:
        X = Xt.tocsr()

    if fit:
        scaler = StandardScaler(with_mean=False)
        X = scaler.fit_transform(X)
    else:
        if scaler is None:
            raise ValueError("fit=False nhung khong co scaler da fit")
        X = scaler.transform(X)

    return X, vectorizer, scaler


def pattern_only_ngram_dims() -> int:
    """Kiem chung doc lap: so chieu n-gram tren 10 cot Pattern_* phai ra 1473
    (07 muc 11, buoc 2 - doi chieu voi n_features_in_ cua model PatternTraces)."""
    df = load_joined()
    pattern_cols = [f"Pattern_{i}" for i in range(1, 11)]
    text = df[pattern_cols].fillna("").astype(str).agg(" ".join, axis=1)
    vec = CountVectorizer(ngram_range=cfg.NGRAM_RANGE)
    Xt = vec.fit_transform(text)
    return Xt.shape[1]
