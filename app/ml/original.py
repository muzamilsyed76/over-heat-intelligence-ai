"""The original internship model, reproduced from predictive_maintenance_final_(1).ipynb.

Deliberately independent of pipeline.py: the two feature pipelines must never be mixed.
Assumption: the target is Catastrophic_Failure.shift(-24), which means "24 hours ahead"
only when records are exactly one hour apart. Irregular data is refused, not re-interpreted.
"""
import numpy as np
import pandas as pd
from sklearn import metrics as M
from sklearn.ensemble import RandomForestClassifier

SENSORS = ["Sensor_Temp_C", "Sensor_Vibration_mm", "Sensor_Voltage_V"]
FEATURES = SENSORS + ["Temp_Rolling_Mean_12h", "Vibration_Rolling_Std_12h"]
PARAMS = dict(n_estimators=300, min_samples_leaf=2, class_weight="balanced", random_state=42)

# Outputs saved in the notebook. Shown separately and never overwritten by new runs.
NOTEBOOK_RECORD = {"rows": {"train": 6377, "validation": 1595, "test": 1993}, "threshold": 0.273,
                   "precision": 0.40, "recall": 0.67, "f1": 0.50, "pr_auc": 0.497}


def features(d):
    """d: Timestamp, the three sensor columns and Catastrophic_Failure, one machine, hourly."""
    d = d.copy()
    d["Temp_Rolling_Mean_12h"] = d.Sensor_Temp_C.rolling(window=12).mean()
    d["Vibration_Rolling_Std_12h"] = d.Sensor_Vibration_mm.rolling(window=12).std()
    d = d.dropna().reset_index(drop=True)
    d["Failure_In_24_Hours"] = d.Catastrophic_Failure.shift(-24)
    d = d.iloc[:-24].reset_index(drop=True)
    d = d.drop(columns=["Catastrophic_Failure"])
    d["Failure_In_24_Hours"] = d.Failure_In_24_Hours.astype(int)
    return d


def prepare(frame):
    """Accept the cleaned frame used by the app (timestamp, machine, sensors, failure)."""
    if "failure" not in frame:
        raise ValueError("The original model needs a failure label column (0 or 1).")
    if frame.machine.nunique() != 1:
        raise ValueError("The original method was built for one machine's time series. Upload a single machine.")
    y = pd.to_numeric(frame.failure, errors="coerce")
    if y.isna().any() or not y.isin([0, 1]).all():
        raise ValueError("Failure labels must all be 0 or 1.")
    d = frame.sort_values("timestamp")
    if not (d.timestamp.diff().dropna() == pd.Timedelta("1h")).all():
        raise ValueError("Records must be exactly one hour apart, because the original target is shift(-24).")
    return pd.DataFrame({"Timestamp": d.timestamp.values, "Sensor_Temp_C": d.temperature.values,
                         "Sensor_Vibration_mm": d.vibration.values, "Sensor_Voltage_V": d.voltage.values,
                         "Catastrophic_Failure": y.values})


def scores(y, predicted):
    return {"precision": float(M.precision_score(y, predicted, zero_division=0)),
            "recall": float(M.recall_score(y, predicted, zero_division=0)),
            "f1": float(M.f1_score(y, predicted, zero_division=0)),
            "accuracy": float(M.accuracy_score(y, predicted)),
            "confusion": M.confusion_matrix(y, predicted, labels=[0, 1]).tolist()}


def evaluate(raw):
    d = features(raw)
    X, y = d[FEATURES], d.Failure_In_24_Hours
    test_start = int(len(d) * 0.8)
    val_start = int(test_start * 0.8)
    parts = {"train": slice(0, val_start), "validation": slice(val_start, test_start), "test": slice(test_start, None)}
    counts = {k: {"rows": len(y.iloc[s]), "failures": int(y.iloc[s].sum())} for k, s in parts.items()}
    if len(d) < 200 or any(c["failures"] == 0 for c in counts.values()):
        raise ValueError("Not enough labelled failures in each time split to evaluate the model reliably.")
    model = RandomForestClassifier(**PARAMS).fit(X.iloc[parts["train"]], y.iloc[parts["train"]])
    val_p = model.predict_proba(X.iloc[parts["validation"]])[:, 1]
    precision, recall, thresholds = M.precision_recall_curve(y.iloc[parts["validation"]], val_p)
    f1 = 2 * precision * recall / (precision + recall + 1e-9)
    threshold = float(thresholds[np.nanargmax(f1[:-1])])
    y_test = y.iloc[parts["test"]]
    p = model.predict_proba(X.iloc[parts["test"]])[:, 1]
    return {"model": "Original Internship Model", "parameters": PARAMS, "features": FEATURES,
            "target": "Catastrophic_Failure.shift(-24)", "split": counts, "threshold": threshold,
            "tuned": scores(y_test, p >= threshold), "default": scores(y_test, p >= 0.5),
            "baseline": scores(y_test, np.zeros(len(y_test), int)),
            "pr_auc": float(M.average_precision_score(y_test, p)),
            "importance": {k: float(v) for k, v in zip(FEATURES, model.feature_importances_)},
            "note": "Failures are very rare in the test period, so these figures are uncertain."}
