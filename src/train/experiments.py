"""Dinh nghia bo cot cho tung thi nghiem E0-E4 (07 muc 9)."""

from . import config as cfg

# E0: 36 feature day du
E0_NUM = list(cfg.NUM_COLS)
E0_TEXT = list(cfg.TEXT_COLS)

# E1: E0 bo TCP (4 so + 1 text) + Install (3 so)  -> 28 feature
E1_NUM = [c for c in cfg.NUM_COLS
          if c not in cfg.TCP_NUM_COLS and c not in cfg.INSTALL_NUM_COLS]
E1_TEXT = [c for c in cfg.TEXT_COLS if c not in cfg.TCP_TEXT_COLS]

# E2: E1 bo them 3 cot Filetop dang TEXT -> 25 feature
E2_NUM = list(E1_NUM)
E2_TEXT = [c for c in E1_TEXT if c not in cfg.FILETOP_TEXT_COLS]

assert len(E0_NUM) + len(E0_TEXT) == 36
assert len(E1_NUM) + len(E1_TEXT) == 28
assert len(E2_NUM) + len(E2_TEXT) == 25

# name -> (num_cols, text_cols, mo_ta)
FEATURE_SETS = {
    "E0": (E0_NUM, E0_TEXT, "36 feature day du (theo bang 04)"),
    "E1": (E1_NUM, E1_TEXT, "28 feature - bo TCP(5) + Install(3)"),
    "E2": (E2_NUM, E2_TEXT, "25 feature - E1 bo them Filetop text(3)"),
    "E4": (E0_NUM, E0_TEXT, "36 feature, sieu tham so theo repo (chi RF 10/10)"),
}

# E0-leak / E0-clean dung chung bo cot E0, khac nhau o fit_scope
VARIANT_FEATURE_SET = {
    "E0-leak": "E0",
    "E0-clean": "E0",
    "E1": "E1",
    "E2": "E2",
    "E4": "E0",
}

VARIANT_FIT_SCOPE = {
    "E0-leak": "all_data",
    "E0-clean": "train_only",
    "E1": "train_only",
    "E2": "train_only",
    "E4": "train_only",
}

VARIANT_MODEL_PARAMS = {
    "E0-leak": cfg.MODEL_PARAMS_PAPER,
    "E0-clean": cfg.MODEL_PARAMS_PAPER,
    "E1": cfg.MODEL_PARAMS_PAPER,
    "E2": cfg.MODEL_PARAMS_PAPER,
    "E4": cfg.MODEL_PARAMS_REPO,
}
