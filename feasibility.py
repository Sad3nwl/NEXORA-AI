"""Feasibility test on BPIC 2014 (Rabobank) incident activity log.
Task: after the first K events of an incident, predict whether it will run long.
Run: python feasibility.py Detail_Incident_Activity.csv"""
import sys
import numpy as np
import  pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, recall_score, precision_score

PATH = sys.argv[1] if len(sys.argv) > 1 else "C:\\Users\\LENOVO\\Desktop\\nexora\\NEXORA-AI\\data\\Detail_Incident_Activity (1).csv"
K = 3                      # prediction made after the 3rd event of the incident
LONG_DAYS = 4              # our own assumption for "long" (no SLA field in this file)
d = pd.read_csv(PATH, sep=";", low_memory=False)
d["t"] = pd.to_datetime(d["DateStamp"], format="%d-%m-%Y %H:%M:%S")
d = d.sort_values(["Incident ID", "t", "IncidentActivity_Number"])

# ---- 1. monthly volume: find the window where the log is complete
opened = d.groupby("Incident ID")["t"].min()
print("incidents opened per month:\n", opened.dt.to_period("M").value_counts().sort_index().to_string(), "\n")

# ---- 2. one row per incident: only what is known after K events + the outcome
g = d.groupby("Incident ID")
inc = pd.DataFrame({"open": g["t"].min(), "last": g["t"].max(), "n": g.size()})
inc["days"] = (inc["last"] - inc["open"]).dt.total_seconds() / 86400
first = d.groupby("Incident ID").head(K)
f = first.groupby("Incident ID")
feat = pd.DataFrame({
    "elapsed_h_at_K": (f["t"].max() - f["t"].min()).dt.total_seconds() / 3600,
    "groups_at_K": f["Assignment Group"].nunique(),
    "reassign_at_K": f["IncidentActivity_Type"].apply(lambda s: (s == "Reassignment").sum()),
    "has_km": f["KM number"].apply(lambda s: s.notna().any()).astype(int),
    "first_group": f["Assignment Group"].first(),
})
for typ in ["Assignment", "Operator Update", "Status Change", "Update", "Caused By CI", "Open"]:
    feat["k_" + typ.replace(" ", "_")] = f["IncidentActivity_Type"].apply(lambda s, t=typ: (s == t).sum())
inc = inc.join(feat)
inc["hour"] = inc["open"].dt.hour; inc["dow"] = inc["open"].dt.dayofweek
inc = inc[inc["n"] >= K]

# ---- 3. window: complete months only, and enough follow-up time to see the outcome
inc = inc[(inc["open"] >= "2013-10-01") & (inc["open"] <= "2014-03-15")].copy()
inc["long"] = (inc["days"] > LONG_DAYS).astype(int)
top = inc["first_group"].value_counts().index[:30]
inc["first_group"] = np.where(inc["first_group"].isin(top), inc["first_group"], "OTHER")
inc = pd.concat([inc, pd.get_dummies(inc["first_group"], prefix="g")], axis=1)
print(f"usable incidents: {len(inc)}, long (> {LONG_DAYS} d): {inc['long'].mean():.1%}")

# ---- 4. time-based split: train on the past, test on the future
cut = pd.Timestamp("2014-01-31")
tr, te = inc[inc["open"] < cut], inc[inc["open"] >= cut]
print(f"train {len(tr)} (to {cut.date()}), test {len(te)}, test long rate {te['long'].mean():.1%}")
cols = [c for c in inc.columns if c.startswith(("k_", "g_")) or c in
        ["elapsed_h_at_K", "groups_at_K", "reassign_at_K", "has_km", "hour", "dow"]]
base = ["hour", "dow"]
def ev(name, model, cs):
    model.fit(tr[cs].astype(float), tr["long"])
    p = model.predict_proba(te[cs].astype(float))[:, 1]
    thr = np.quantile(p, 1 - te["long"].mean())        # flag as many as the true long rate
    pr = (p >= thr).astype(int)
    print(f"{name:34s} AUC {roc_auc_score(te['long'], p):.3f}  recall {recall_score(te['long'], pr):.2f}  precision {precision_score(te['long'], pr):.2f}")
    return model
und = te["elapsed_h_at_K"] <= LONG_DAYS * 24   # incidents whose outcome is not already decided when scored
print(f"test incidents already older than {LONG_DAYS} days at scoring (long by definition): {(~und).sum()} of {len(te)}")
print()
ev("baseline: hour + weekday only", LogisticRegression(max_iter=1000), base)
ev("logistic regression (all features)", LogisticRegression(max_iter=3000), cols)
m = ev("gradient boosting (all features)", HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=250, random_state=0), cols)

pu = m.predict_proba(te.loc[und, cols].astype(float))[:, 1]
print(f"gradient boosting, undecided incidents only: AUC {roc_auc_score(te.loc[und, 'long'], pu):.3f} (long rate {te.loc[und, 'long'].mean():.1%})")

# ---- 5. daily volume anomaly detector: compare each day with the same weekday in the previous 4 weeks
# NOTE: weekends are ~5 incidents/day vs ~350 on weekdays, so a plain rolling median finds nothing.
# Known weakness: holidays distort the 4-week baseline (needs a holiday calendar).
daily = d[d["IncidentActivity_Type"] == "Open"].set_index("t").resample("D").size()["2013-10-01":"2014-03-15"]
hist = pd.concat([daily.shift(7 * i) for i in range(1, 5)], axis=1)
typ, sd = hist.median(axis=1), hist.std(axis=1).replace(0, np.nan)
out = pd.DataFrame({"incidents": daily, "typical": typ.round(0), "ratio": (daily / typ).round(2), "z": ((daily - typ) / sd).round(1)}).dropna()
flag = out[(out["ratio"] > 1.4) & (out["z"] > 3)]
print(f"\nspike days (ratio > 1.4 and z > 3): {len(flag)} of {len(out)}")
print(flag.sort_values("z", ascending=False).head(8).to_string())
