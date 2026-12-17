import numpy as np, pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn import metrics as M

S = ["temperature", "vibration", "voltage"]
ALIASES = {"timestamp": ["timestamp", "datetime"], "machine": ["machine_id", "machine"],
  "temperature": ["sensor_temp_c", "temperature", "temp"], "vibration": ["sensor_vibration_mm", "vibration"],
  "voltage": ["sensor_voltage_v", "voltage"], "failure": ["catastrophic_failure", "failure_label", "failure_flag", "failure"]}
CHART_POINTS = 500  # per machine in the response; the database keeps every row
LIMITS = {"temperature": (-50, 250), "vibration": (0, 500), "voltage": (0, 1000)}

def suggest(cols):
    low = {str(c).strip().lower(): c for c in cols}
    return {k: next((low[a] for a in v if a in low), "") for k, v in ALIASES.items()}

def demo():
    r = np.random.default_rng(42); out = []
    for m in range(1, 6):
        n = 1500; t, v, u = r.normal(65, 3, n), r.normal(2, .25, n), r.normal(230, 4, n); f = np.zeros(n, int)
        for i in range(150, n, 230):
            i += int(r.integers(-30, 30)); i = min(i, n - 1); ramp = np.linspace(0, 1, 36)
            t[i-35:i+1] += 22*ramp; v[i-35:i+1] += 2.5*ramp; f[i] = 1
        if m == 1: t[-12:] += np.linspace(5, 25, 12)
        out.append(pd.DataFrame({"Timestamp": pd.date_range("2026-01-01", periods=n, freq="h"), "Machine_ID": f"DEMO-{m}",
            "Sensor_Temp_C": t.round(2), "Sensor_Vibration_mm": v.round(3), "Sensor_Voltage_V": u.round(2), "Failure_Label": f}))
    return pd.concat(out, ignore_index=True)

def clean(raw, mp):
    need = ["timestamp", *S]
    if any(mp.get(k) not in raw.columns for k in need): raise ValueError("Map timestamp, temperature, vibration and voltage.")
    used = [c for c in mp.values() if c]
    if len(used) != len(set(used)): raise ValueError("Each column can be mapped only once.")
    d = pd.DataFrame({k: raw[c] for k, c in mp.items() if k in ALIASES and c in raw.columns})
    missing = {k: int(d[k].isna().sum()) for k in d.columns}
    d["timestamp"] = pd.to_datetime(d.timestamp, errors="coerce", format="mixed")
    bad_time = int((d.timestamp.isna() & raw[mp["timestamp"]].notna()).sum())
    bad_sensor = {c: int(((pd.to_numeric(d[c], errors="coerce").isna() | ~pd.to_numeric(d[c], errors="coerce").between(*LIMITS[c])) & d[c].notna()).sum()) for c in S}
    for c in S:
        d[c] = pd.to_numeric(d[c], errors="coerce"); d.loc[~d[c].between(*LIMITS[c]), c] = np.nan
    d["machine"] = d["machine"].astype(str) if "machine" in d else "M-1"
    bad = int(d[need].isna().any(axis=1).sum()); d = d.dropna(subset=need)
    dup = int(d.duplicated(["machine", "timestamp"]).sum()); d = d.drop_duplicates(["machine", "timestamp"])
    if len(d) < 30: raise ValueError("At least 30 valid rows are needed.")
    q = {"rows": len(raw), "used": len(d), "invalid_or_missing": bad, "duplicates": dup, "score": round(100*len(d)/len(raw), 1), "missing": missing, "invalid_timestamps": bad_time,
         "invalid_sensor_values": bad_sensor, "duplicate_rows": int(raw.duplicated().sum())}
    return d.sort_values(["machine", "timestamp"]).reset_index(drop=True), q

def predict(d, keep=None):
    if "failure" not in d: return {"status": "No failure column, so only anomaly detection was run."}
    y_raw = pd.to_numeric(d.failure, errors="coerce")
    if not y_raw.dropna().isin([0, 1]).all() or y_raw.isna().any(): return {"status": "Failure labels must all be 0 or 1."}
    parts = []
    for _, g in d.assign(failure=y_raw).groupby("machine"):
        x = g.set_index("timestamp"); f = x[S].copy()
        f["temp_mean_24h"] = x.temperature.rolling("24h").mean()
        f["vib_std_24h"] = x.vibration.rolling("24h").std().fillna(0)
        for c in S: f[c + "_change"] = x[c].diff().fillna(0)
        times = x.index.values; fails = times[x.failure.values == 1]; day = np.timedelta64(24, "h")
        a = np.searchsorted(fails, times, "right"); b = np.searchsorted(fails, times + day, "right")
        f["y"] = (b > a).astype(int); f["known"] = times + day <= times[-1]; f["latest"] = False
        f.iloc[-1, f.columns.get_loc("latest")] = True; f["machine"] = g.machine.iloc[0]
        parts.append(f.reset_index())
    f = pd.concat(parts, ignore_index=True)
    cols = [c for c in f if c not in ("timestamp", "y", "known", "latest", "machine")]
    k = f[f.known]; a, b = k.timestamp.quantile([.6, .8]); gap = pd.Timedelta("24h")
    tr = k[k.timestamp < a - gap]; va = k[(k.timestamp >= a) & (k.timestamp < b - gap)]; te = k[k.timestamp >= b]
    if int(y_raw.sum()) < 10 or any(s.y.nunique() < 2 for s in (tr, va, te)) or tr.y.sum() < 20:
        return {"status": "Too few failure examples across the time splits for a reliable model. Anomaly detection only."}
    models = {"Random Forest": RandomForestClassifier(n_estimators=150, min_samples_leaf=2, class_weight="balanced", random_state=42, n_jobs=-1),
              "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000))}
    res, fitted = {}, {}
    for name, m in models.items():
        m.fit(tr[cols], tr.y); pv = m.predict_proba(va[cols])[:, 1]
        p, r, th = M.precision_recall_curve(va.y, pv); th_best = float(th[np.argmax(2*p[:-1]*r[:-1]/(p[:-1]+r[:-1]+1e-9))])
        pt = m.predict_proba(te[cols])[:, 1]; yp = pt >= th_best
        res[name] = {"precision": M.precision_score(te.y, yp, zero_division=0), "recall": M.recall_score(te.y, yp), "f1": M.f1_score(te.y, yp),
            "pr_auc": M.average_precision_score(te.y, pt), "val_pr_auc": M.average_precision_score(va.y, pv), "threshold": th_best,
            "confusion": M.confusion_matrix(te.y, yp, labels=[0, 1]).tolist()}
        fitted[name] = m
    if keep is not None: keep.update(fitted)
    best = max(res, key=lambda n: res[n]["val_pr_auc"]); last = f[f.latest]
    scores = fitted[best].predict_proba(last[cols])[:, 1]
    imp = dict(zip(cols, fitted["Random Forest"].feature_importances_.round(3).tolist()))
    return {"status": "ok", "best": best, "models": res, "importance": imp,
            "risk": [{"machine": m, "score": float(s), "flag": bool(s >= res[best]["threshold"])} for m, s in zip(last.machine, scores)]}

def describe(d):
    """Histograms and IQR outlier counts per sensor."""
    out = {}
    for c in S:
        n, edges = np.histogram(d[c], bins=20)
        q1, q3 = d[c].quantile([.25, .75]); lo, hi = q1 - 1.5*(q3-q1), q3 + 1.5*(q3-q1)
        out[c] = {"counts": n.tolist(), "edges": edges.round(3).tolist(), "outliers": int((~d[c].between(lo, hi)).sum()),
                  "low": round(float(lo), 3), "high": round(float(hi), 3)}
    return out

def analyze(raw, mp, keep=None):
    d, q = clean(raw, mp)
    forest = IsolationForest(contamination=.03, random_state=42)
    d["anomaly"] = forest.fit_predict(d[S]) == -1
    d["anomaly_score"] = -forest.score_samples(d[S])
    med = d[S].median(); spread = (d[S] - med).abs().median().replace(0, 1) * 1.4826
    machines, alerts = [], []
    for name, g in d.groupby("machine"):
        last = g.iloc[-1]; z = (last[S] - med).abs() / spread; worst = z.astype(float).idxmax()
        status = "Critical" if z.max() > 6 else "Warning" if z.max() > 3 or last.anomaly else "Normal"
        machines.append({"machine": name, "status": status, "time": str(last.timestamp), **{c: float(last[c]) for c in S}, "anomalies": int(g.anomaly.sum()), "mean": g[S].mean().round(2).to_dict()})
        if status != "Normal": alerts.append({"machine": name, "level": status, "reason": f"Latest {worst} is {z.max():.1f} robust deviations from the dataset median" if z.max() > 3 else "Latest reading is an unusual sensor combination"})
    for c in S: d["z_" + c] = ((d[c] - med[c]) / spread[c]).round(2)
    flagged = d[d.anomaly].sort_values("anomaly_score", ascending=False)
    anomaly_list = [{"machine": r.machine, "time": str(r.timestamp), "score": round(float(r.anomaly_score), 4),
                     **{c: float(getattr(r, c)) for c in S}, "deviation": {c: float(getattr(r, "z_" + c)) for c in S}} for r in flagged.head(200).itertuples()]
    if keep is not None: keep["frame"] = d
    trends = {n: {"time": t.timestamp.astype(str).tolist(), "anomaly": t.anomaly.tolist(), "score": t.anomaly_score.round(4).tolist(), **{c: t[c].tolist() for c in S}} for n, t in ((n, x.tail(CHART_POINTS)) for n, x in d.groupby("machine"))}
    corr = d[S].corr().round(2).astype(object); corr = corr.where(corr.notna(), None).to_dict()
    first = d.machine.iloc[0]; g = d[d.machine == first].tail(CHART_POINTS)
    return {"quality": q, "stats": d[S].describe().round(2).to_dict(), "machines": machines, "alerts": alerts, "trends": trends, "correlation": corr,
            "distribution": describe(d), "anomaly_list": anomaly_list, "anomaly_total": int(d.anomaly.sum()),
            "trend": {"machine": first, "time": g.timestamp.astype(str).tolist(), **{c: g[c].tolist() for c in S}}, "prediction": predict(d)}
