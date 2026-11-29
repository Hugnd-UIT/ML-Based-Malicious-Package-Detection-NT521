"""Tinh metric + cac phep kiem tinh nhat quan (07 muc 10)."""

from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support,
    roc_auc_score, cohen_kappa_score, confusion_matrix,
)


def compute_metrics(y_true, y_pred, proba) -> dict:
    acc = accuracy_score(y_true, y_pred)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0)
    try:
        auc = roc_auc_score(y_true, proba)
    except ValueError:
        auc = float("nan")
    kappa = cohen_kappa_score(y_true, y_pred)
    cm = confusion_matrix(y_true, y_pred)   # [[TN, FP], [FN, TP]]
    tn, fp, fn, tp = cm.ravel()

    return {
        "accuracy": acc,
        "precision_weighted": precision,
        "recall_weighted": recall,
        "f1_weighted": f1,
        "roc_auc": auc,
        "cohen_kappa": kappa,
        "TP": int(tp), "TN": int(tn), "FP": int(fp), "FN": int(fn),
    }


def consistency_checks(metrics: dict, n_test: int) -> dict:
    """Bon phep kiem 07 muc 10.3. Tra ve dict {ten_phep_kiem: pass/fail + chi tiet}."""
    tp, tn, fp, fn = metrics["TP"], metrics["TN"], metrics["FP"], metrics["FN"]
    total = tp + tn + fp + fn

    checks = {}
    checks["recall_eq_accuracy"] = {
        "ok": abs(metrics["recall_weighted"] - metrics["accuracy"]) < 1e-9,
        "recall_weighted": metrics["recall_weighted"],
        "accuracy": metrics["accuracy"],
    }
    p, r, f1 = metrics["precision_weighted"], metrics["recall_weighted"], metrics["f1_weighted"]
    checks["f1_between_p_r"] = {
        "ok": min(p, r) - 1e-9 <= f1 <= max(p, r) + 1e-9,
        "precision": p, "recall": r, "f1": f1,
    }
    checks["confusion_sum_eq_test_size"] = {
        "ok": total == n_test,
        "sum_cm": total, "n_test": n_test,
    }
    checks["tp_fn_eq_malicious_in_test"] = {
        "ok": None,   # dien o noi goi (can biet so mau doc that trong tap test)
        "tp_plus_fn": tp + fn,
    }
    return checks
