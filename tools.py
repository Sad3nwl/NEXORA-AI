"""Four tools for the Ops Risk Agent, built on the BPIC 2014 (Rabobank) incident activity log.
Every tool takes `as_of` (monitoring date) and returns a plain dict the LLM can read.
The log is replayed: a tool only looks at events up to `as_of`, so monitoring is simulated, not live."""
import os, functools, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

DATA_PATH = os.getenv("DATA_PATH", os.path.join(os.path.dirname(__file__), "data", "Detail_Incident_Activity.csv"))
K, LONG_DAYS, OPEN_WINDOW = 3, 4, pd.Timedelta(days=60)      # LONG_DAYS is OUR assumption: the data has no SLA field
TRAIN_FROM, CUTOFF, LAST_OK = pd.Timestamp("2013-10-01"), pd.Timestamp("2014-01-31"), pd.Timestamp("2014-03-15")
TYPES = ["Assignment", "Operator Update", "Status Change", "Update", "Caused By CI", "Open"]
NUM = ["elapsed_h_at_K", "groups_at_K", "reassign_at_K", "has_km", "hour", "dow"] + ["k_" + t.replace(" ", "_") for t in TYPES]

@functools.lru_cache(maxsize=1)
def _events():
    d = pd.read_csv(DATA_PATH, sep=";", low_memory=False)
    d["t"] = pd.to_datetime(d["DateStamp"], format="%d-%m-%Y %H:%M:%S")
    d = d.rename(columns={"Incident ID": "inc", "Assignment Group": "grp", "IncidentActivity_Type": "typ", "IncidentActivity_Number": "num"})
    return d.sort_values(["inc", "t", "num"]).reset_index(drop=True)

@functools.lru_cache(maxsize=1)
def _incidents():
    d = _events(); g = d.groupby("inc")
    inc = pd.DataFrame({"open": g["t"].min(), "last": g["t"].max(), "n": g.size()})
    inc["days"] = (inc["last"] - inc["open"]).dt.total_seconds() / 86400
    f = d.groupby("inc").head(K).groupby("inc")
    feat = pd.DataFrame({"kth_t": f["t"].max(), "elapsed_h_at_K": (f["t"].max() - f["t"].min()).dt.total_seconds() / 3600,
                         "groups_at_K": f["grp"].nunique(), "reassign_at_K": f["typ"].apply(lambda s: (s == "Reassignment").sum()),
                         "has_km": f["KM number"].apply(lambda s: s.notna().any()).astype(int), "first_group": f["grp"].first()})
    for t in TYPES: feat["k_" + t.replace(" ", "_")] = f["typ"].apply(lambda s, t=t: (s == t).sum())
    inc = inc.join(feat); inc = inc[inc["n"] >= K].copy()
    inc["hour"], inc["dow"] = inc["open"].dt.hour, inc["open"].dt.dayofweek
    return inc

def _X(df, top):
    X = df[NUM].astype(float).copy()
    fg = df["first_group"].where(df["first_group"].isin(top), "OTHER")
    for g in top + ["OTHER"]: X["g_" + g] = (fg == g).astype(float)
    return X

@functools.lru_cache(maxsize=1)
def _model():
    inc = _incidents(); tr = inc[(inc["open"] >= TRAIN_FROM) & (inc["open"] < CUTOFF)]
    top = list(tr["first_group"].value_counts().index[:30])
    m = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=250, random_state=0)
    m.fit(_X(tr, top).values, (tr["days"] > LONG_DAYS).astype(int))
    return m, top

@functools.lru_cache(maxsize=24)
def _snapshot(t):
    """Incidents open at time t. Open = no 'Closed' event yet, or a 'Reopen' after the last 'Closed'.
    (Using 'last event != Closed' was wrong: 21k closed incidents end with post-close events such as 'Caused By CI'.)
    Only incidents opened within the last 60 days are kept (older ones without a Closed event are data artefacts)."""
    d = _events(); dd = d[d["t"] <= t]
    last = dd.groupby("inc").tail(1).set_index("inc")[["grp", "typ", "t"]]
    closed = dd[dd["typ"] == "Closed"].groupby("inc")["t"].max()
    reopen = dd[dd["typ"] == "Reopen"].groupby("inc")["t"].max()
    c, r = closed.reindex(last.index), reopen.reindex(last.index)
    last = last[c.isna() | (r > c)]
    first_t = d.groupby("inc")["t"].min()
    return last[first_t.reindex(last.index) >= t - OPEN_WINDOW]

def _day(as_of): return pd.Timestamp(as_of)

def predict_delay_risk(as_of, top_n=10):
    """Open incidents most likely to run long (> 4 days), scored after their 3rd event."""
    t = _day(as_of)
    if t <= CUTOFF or t > LAST_OK:
        return {"error": f"Model was trained on incidents before {CUTOFF.date()}; use as_of between {(CUTOFF + pd.Timedelta(days=1)).date()} and {LAST_OK.date()}."}
    inc, op = _incidents(), _snapshot(t)
    # only score incidents whose outcome is still undecided: not yet older than LONG_DAYS (else they are 'long' by definition)
    age_h = (t - inc["open"]).dt.total_seconds() / 3600
    cand = inc[inc.index.isin(op.index) & (inc["kth_t"] <= t) & (age_h <= LONG_DAYS * 24) & (inc["elapsed_h_at_K"] <= LONG_DAYS * 24)]
    m, top = _model(); p = m.predict_proba(_X(cand, top).values)[:, 1]
    cand = cand.assign(p=p).sort_values("p", ascending=False)
    rows = [{"incident": i, "group": r.first_group, "risk": round(float(r.p), 2), "open_hours": round((t - r.open).total_seconds() / 3600)} for i, r in cand.head(top_n).iterrows()]
    return {"as_of": str(t.date()), "open_scored": int(len(cand)), "already_older_than_4_days_not_scored": int(len(op) - len(cand)), "high_risk_count_p>=0.5": int((p >= 0.5).sum()), "top_risk": rows,
            "definition": f"'long' = more than {LONG_DAYS} days (our assumption, no SLA in data)",
            "model_quality": "measured on Feb-Mar 2014 test: AUC 0.77; of incidents flagged at an equal-rate threshold about half were truly long vs ~22% base rate"}

def detect_volume_spike(as_of, lookback_days=7):
    """Days with an unusual number of new incidents vs the same weekday in the previous 4 weeks."""
    d = _events(); daily = d[d["typ"] == "Open"].set_index("t").resample("D").size()
    hist = pd.concat([daily.shift(7 * i) for i in range(1, 5)], axis=1)
    typ, sd = hist.median(axis=1), hist.std(axis=1).replace(0, np.nan)
    out = pd.DataFrame({"incidents": daily, "typical": typ, "ratio": daily / typ.clip(lower=1), "z": (daily - typ) / sd}).dropna()
    t = _day(as_of).normalize(); win = out[(out.index > t - pd.Timedelta(days=lookback_days)) & (out.index <= t)]
    flag = win[(win["ratio"] > 1.4) & (win["z"] > 3)]
    return {"as_of": str(t.date()), "days_checked": int(len(win)), "spikes": [{"date": str(i.date()), "incidents": int(r.incidents), "typical": int(r.typical), "ratio": round(float(r.ratio), 1)} for i, r in flag.iterrows()],
            "caveat": "baseline ignores public holidays, so holiday weeks can create false alarms"}

def find_ping_pong(as_of, min_groups=4, top_n=10):
    """Open incidents bounced between many support groups or reopened."""
    t = _day(as_of); op = _snapshot(t).index
    dd = _events(); dd = dd[(dd["t"] <= t) & dd["inc"].isin(op)]
    s = dd.groupby("inc").agg(groups=("grp", "nunique"), reassignments=("typ", lambda x: int((x == "Reassignment").sum())),
                              reopens=("typ", lambda x: int((x == "Reopen").sum())), events=("typ", "size"))
    s = s[s["groups"] >= min_groups].sort_values(["groups", "reassignments"], ascending=False)
    return {"as_of": str(t.date()), "open_incidents": int(len(op)), "bounced_count": int(len(s)),
            "worst": [{"incident": i, "groups": int(r.groups), "reassignments": r.reassignments, "reopens": r.reopens} for i, r in s.head(top_n).iterrows()]}

def team_pressure(as_of, top_n=5):
    """Support groups whose open backlog is well above their usual level (same weekday, previous 4 weeks)."""
    t = _day(as_of); now = _snapshot(t)["grp"].value_counts()
    hist = pd.concat([_snapshot(t - pd.Timedelta(days=7 * i))["grp"].value_counts() for i in range(1, 5)], axis=1).fillna(0)
    df = pd.DataFrame({"open_now": now}).join(hist.median(axis=1).rename("typical")).fillna({"typical": 0})
    df["ratio"] = df["open_now"] / df["typical"].clip(lower=1); df = df[df["open_now"] >= 10].sort_values("ratio", ascending=False)
    return {"as_of": str(t.date()), "groups_checked": int(len(df)), "most_loaded": [{"group": g, "open_now": int(r.open_now), "typical": int(r.typical), "ratio": round(float(r.ratio), 1)} for g, r in df.head(top_n).iterrows()]}

TOOL_FUNCS = {"predict_delay_risk": predict_delay_risk, "detect_volume_spike": detect_volume_spike,
              "find_ping_pong": find_ping_pong, "team_pressure": team_pressure}
