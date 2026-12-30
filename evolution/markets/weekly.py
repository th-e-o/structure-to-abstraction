"""Second measure: themes filed by a small model, by week, first period only. Usage: weekly.py changes.csv titles.csv filed.json"""
import sys, json
import numpy as np, pandas as pd
import test as T
G = {"oil": ["Iran nuclear", "Gulf states", "Gaza conflict", "Israel politics"], "inflation": ["US inflation"], "fed": ["Federal Reserve policy", "Fed independence"],
     "war": ["Ukraine war", "Gaza conflict", "Iran nuclear", "Israel politics", "Syria", "Venezuela", "Asia security", "Defense spending"],
     "tariffs": ["Trump tariffs", "US-China trade war", "US-EU trade", "Canada trade", "India trade"], "ai": ["AI capex boom", "Semiconductors", "Nvidia", "OpenAI", "Data centers"]}
t = pd.read_csv(sys.argv[2], dtype={"id": str}); lab = json.load(open(sys.argv[3])); t = t[t.id.isin(lab)]
w = pd.to_datetime(t.week); D = pd.DataFrame({k: t.id.map(lambda i: bool(set(lab[i]) & set(v))).astype(int) for k, v in G.items()}); n = D.groupby(w).size(); c = D.groupby(w).sum()
p = pd.read_csv(sys.argv[1], parse_dates=["day"], index_col="day")[T.TH]; pw = p.groupby(p.index - pd.to_timedelta(p.index.weekday, unit="D")).sum()
kw = pd.read_csv(T.H / "out/counts.csv", parse_dates=["day"], index_col="day"); k = kw.groupby(kw.index - pd.to_timedelta(kw.index.weekday, unit="D")).sum()
x = pd.DataFrame({q: np.log((c[q] + .5) / (n - c[q] + .5)) for q in T.TH}); kx = pd.DataFrame({q: np.log((k[q + "_all"] + .5) / (k.n - k[q + "_all"] + .5)) for q in T.TH})
print("titles filed", len(t), "weeks", len(c)); print("titles a week", c.mean().round(1).to_dict()); a = x.index <= T.SPLIT - pd.Timedelta(days=6)
print("agreement with word counts, r over first-period weeks", {q: round(x[q][a].corr(kx[q]), 2) for q in T.TH})
x = (x - x.shift(1).rolling(4).mean()).iloc[4:]; x = x[x.index <= T.SPLIT - pd.Timedelta(days=6)]; P = pw.reindex(x.index); assert P.notna().all().all()
T.L, T.MIN = 2, 5; f = T.family(x, P); S = np.abs(T.shifts(x, P)); f["p_alone"] = ((S >= f.t.abs().values).sum(0) + 1) / (len(S) + 1); f["pass"] = f.t.abs() > np.quantile(S.max(1), .95)
print("weeks tested", len(x), "critical |t|", round(np.quantile(S.max(1), .95), 2)); print(f.round(3).to_string())
