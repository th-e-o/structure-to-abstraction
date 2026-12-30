"""What size of link would the 36 tests have missed? First period only. A link is planted between shifted attention and the real price changes.
Also a check that days line up: titles that do report the asset's move, against the size of that move (added after the main result)."""
import sys
import numpy as np, pandas as pd
import test as T
f, crit, S, X, P = T.run(sys.argv[1]); a = X.index <= T.SPLIT; X, P = X[a], P[a]; n = len(X)
def z(v): return (v - v.mean()) / v.std()
for r in (.1, .15, .2, .25, .3, .35, .4):
    hit = {q: [] for q in ("with", "before", "after")}
    for s in range(T.MIN, n - T.MIN + 1, 4):
        for k in T.TH:
            x = np.roll(X[k].values, s)
            for p in (P[k].values, P[k].abs().values):
                b = r / np.sqrt(1 - r * r)
                # plant on the part of the cause that its own lags do not explain
                def new(v):
                    t = np.arange(T.L, n); C = np.column_stack([np.ones(len(t)), T.lags(v, t, 1)]); e = np.zeros(n); e[t] = v[t] - C @ np.linalg.lstsq(C, v[t], rcond=None)[0]; return e / e.std(), e.std()
                (ix, sx), (ip, sp) = new(x), new(p)
                hit["with"].append(abs(T.one(x, p + b * sp * ix, "with")[0]) > crit)
                hit["before"].append(abs(T.one(x, p + b * sp * np.r_[0, ix[:-1]], "before")[0]) > crit)
                hit["after"].append(abs(T.one(x + b * sx * np.r_[0, ip[:-1]], p, "after")[0]) > crit)
    print(f"planted r {r:.2f}  found: " + "  ".join(f"{q} {100*np.mean(v):.0f}%" for q, v in hit.items()))
c = pd.read_csv(T.H / "out/counts.csv", parse_dates=["day"], index_col="day")
if "oil_own" in c:
    X2, P2 = T.load(sys.argv[1], "_own"); a = X2.index <= T.SPLIT; g = T.family(X2[a], P2[a]); print(g[g.measure == "size"].round(2).to_string())
