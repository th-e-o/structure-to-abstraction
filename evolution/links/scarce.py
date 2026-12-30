"""Same detection when the reading half has few titles, and what becomes of detected links. Usage: scarce.py TITLES.pkl"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import links as L

SIZES = (.05, .1, .25, .5)


def one(a):
    M, wk, half, src, size, seed = a; r = np.random.default_rng(seed); k = r.random(len(M)) < size; full, cut = L.counts(M, wk, half, src), L.counts(M[k], wk[k], half[k], src[k]); rows = []
    for t in range(2, len(full[0])):
        V = [L.view(*(x[:, h] for x in full), t) for h in (0, 1)]; ok = V[0]["ok"] & V[1]["ok"]; sq = np.zeros((L.K, L.K), bool); sq[L.IU] = ok; sq |= sq.T
        for h in (0, 1):
            y = V[1 - h]
            for m, s in L.scores(L.view(*(x[:, h] for x in cut), t, sq), ok).items():
                o = np.argsort(-(s + 1e-9 * r.random(len(s))), kind="stable"); rows.append(dict(size=size, seed=seed, t=t, half=h, method=m, hit=(y["up"][ok][o[:20]].mean() + y["down"][ok][o[-20:]].mean()) / 2))
    return rows


def persist(C):
    O, E, m, N = (x.sum(1) for x in C); rows = []; T = len(O)
    for t in range(2, T):
        v = L.view(O, E, m, N, t); ok = np.flatnonzero(v["ok"]); a = ok[L.bh(v["pz"][ok])]; e0, o0 = E[t - 2:t].sum(0)[L.IU], O[t - 2:t].sum(0)[L.IU]
        for i in a:
            r = dict(t=t, a=L.NAMES[L.IU[0][i]], b=L.NAMES[L.IU[1][i]], way="rise" if v["chance"][i] > 0 else "fall", together=O[t][L.IU][i], expected=round(E[t][L.IU][i], 1), before=o0[i], expected_before=round(e0[i], 1)); s0 = np.log((o0[i] + .5) / (e0[i] + .5)); s1 = np.log((r["together"] + .5) / (E[t][L.IU][i] + .5))
            for k in (1, 2, 3, 6):
                r[f"kept{k}"] = (np.log((O[t + k][L.IU][i] + .5) / (E[t + k][L.IU][i] + .5)) - s0) / (s1 - s0) if t + k < T else np.nan
            rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    d, M, wk, half, src = L.load(sys.argv[1]); rng = np.random.default_rng(1)
    with ProcessPoolExecutor(4) as ex:
        D = pd.DataFrame(sum(ex.map(one, [(M, wk, half, src, s, k) for s in SIZES for k in range(10)]), []))
    P = D.groupby(["size", "t", "method"]).hit.mean().unstack(); R = []; S = []
    for z in SIZES:
        p = P.loc[z]; tune, test = p.index[:5], p.index[5:]
        for f in ("graph", "neighbours"):
            c = max((f"chance + {f} {w}" for w in L.W), key=lambda c: p.loc[tune, c].mean()); R.append(dict(size=z, method=c, counting=p.loc[test, "chance"].mean(), raw_count=p.loc[test, "count"].mean(), graph_alone=p.loc[test, "graph"].mean(), both=p.loc[test, c].mean(), **L.flip(p.loc[test, c] - p.loc[test, "chance"], rng)))
    R = pd.DataFrame(R); R.round(4).to_csv(L.OUT / "scarce.csv", index=False); print(R.round(4).to_string())
    C = L.counts(M, wk, half, src); Q = persist(C); Q.round(3).to_csv(L.OUT / "alarms_list.csv", index=False); print(Q.groupby("way")[["kept1", "kept2", "kept3", "kept6"]].agg(["median", "count", lambda x: (x.dropna() > .5).mean()]).round(2).to_string()); print(Q[Q.way == "rise"].sort_values("together", ascending=False).head(40).iloc[:, :9].to_string()); print(Q[Q.way == "fall"].sort_values("before", ascending=False).head(15).iloc[:, :9].to_string())
    i, j = L.NAMES.index("oil"), L.NAMES.index("inflation"); print(pd.DataFrame(dict(together=C[0].sum(1)[:, i, j], expected=C[1].sum(1)[:, i, j].round(1), oil=C[2].sum(1)[:, i], inflation=C[2].sum(1)[:, j])).T.to_string())
