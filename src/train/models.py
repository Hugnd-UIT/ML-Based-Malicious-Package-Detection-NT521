"""Dung instance model theo ten + tap sieu tham so (07 muc 2.3)."""

from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.svm import SVC, LinearSVC
from sklearn.calibration import CalibratedClassifierCV


def build_model(name: str, params: dict, svm_fast: bool = False):
    if name == "RF":
        return RandomForestClassifier(**params)
    if name == "DT":
        return DecisionTreeClassifier(**params)
    if name == "GB":
        return GradientBoostingClassifier(**params)
    if name == "SVM":
        if svm_fast:
            # Deviation co ghi chu: LinearSVC + Calibrated thay cho SVC(kernel='linear')
            # vi SVC tuyen tinh tren ~168k chieu mat ~4.5 gio (07 muc 2.3).
            base = LinearSVC(random_state=params.get("random_state", 42),
                              dual=False, max_iter=5000)
            return CalibratedClassifierCV(base, cv=3)
        p = dict(params)
        return SVC(**p)
    raise ValueError(f"Model khong ro: {name}")
