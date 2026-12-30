"""Counts pairs of topics in headlines, week by week, and compares ways of spotting a link that appears or fades. Usage: links.py TITLES.pkl (columns title, source, day)"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom, poisson
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler

from topics import BLANK, DROP, TOPICS

OUT = Path(__file__).parent / "out"; NAMES = list(TOPICS); K = len(NAMES); IU = np.triu_indices(K, 1)
HALF = {"Google News Reuters": 0, "Reuters Business": 0, "Investing.com All News": 0, "Investing.com Bond News": 0, "Google News WSJ": 1, "Google News FT": 1, "CNBC Top News": 1, "MarketWatch Top": 1}
W = (.25, .5, 1, 2)


def load(path):
    d = pd.read_pickle(path); k = d.title.str.lower().str.replace(r"\s+[-|]\s+(?:reuters|wsj|the wall street journal|financial times|ft|cnbc|marketwatch|investing\.com)[\w. ]*$", "", regex=True)
    k = k.str.replace(r"\W+", " ", regex=True).str.strip(); keep = ~k.str.contains(DROP, regex=True); d, k = d[keep].copy(), k[keep].str.replace(rf"\b(?:{BLANK})\b", " ", regex=True)
    dup = k.duplicated(); d, k = d[~dup], k[~dup]
    M = np.column_stack([k.str.contains(rf"\b(?:{r})\b", regex=True) for r in TOPICS.values()]); wk = ((pd.to_datetime(d.day) - pd.Timestamp("2025-08-04")).dt.days // 7).to_numpy()
    ok = (wk >= 0) & (wk < 72); return d[ok].reset_index(drop=True), M[ok], wk[ok], d.source.map(HALF).to_numpy()[ok], pd.factorize(d.source)[0][ok]


def counts(M, wk, half, src):
    """together, expected by chance, topic totals and titles, by window of 4 weeks and half"""
    w4 = wk // 4; T = w4.max() + 1; O = np.zeros((T, 2, K, K)); E = O.copy(); n = np.zeros((T, 2, K)); N = np.zeros((T, 2)); X = M.astype(np.float32)
    for c in np.unique(wk * 100 + src):
        i = np.flatnonzero(wk * 100 + src == c); t, h, x = w4[i[0]], half[i[0]], X[i]; m = x.sum(0)
        O[t, h] += x.T @ x; E[t, h] += np.outer(m, m) / len(i); n[t, h] += m; N[t, h] += len(i)
    return O, E, n, N


def strength(o, e):
    s = np.log((o + .5) / (e + .5)); np.fill_diagonal(s, 0); return s


def low(s, r=8):
    v, u = np.linalg.eigh(s); j = np.argsort(-abs(v))[:r]; return (u[:, j] * v[j]) @ u[:, j].T


def signed(c1, c0, p):
    n = c1 + c0; return (c1 - n * p) / np.sqrt(np.maximum(n * p * (1 - p), 1e-9)) * (n > 0)


def view(O, E, n, N, t, ok=None, low_n=20, low_e=1):
    """everything one half says about window t against the two before"""
    o1, o0, e1, e0 = O[t], O[t - 2:t].sum(0), E[t], E[t - 2:t].sum(0); a = (n[t] >= low_n) & (n[t - 2:t].sum(0) >= low_n); ok = np.outer(a, a) & (e1 >= low_e) & (e0 >= low_e) if ok is None else ok
    p = e1 / np.maximum(e1 + e0, 1e-9); q = N[t] / (N[t] + N[t - 2:t].sum()); s1, s0 = strength(o1, e1), strength(o0, e0); z = np.where(ok, signed(o1, o0, p), 0)
    near = np.argsort(-(s1 + s0) + 99 * np.eye(K), 1)[:, :5]; nb = z[:, near].mean(2); nb = (nb + nb.T) / 2
    pv = lambda pr: (binom.sf(o1 - 1, o1 + o0, pr), binom.cdf(o1, o1 + o0, pr))
    return dict(ok=ok[IU], count=(o1 / N[t] - o0 / N[t - 2:t].sum())[IU], chance=z[IU], graph=(low(s1) - low(s0))[IU], nb=nb[IU], up=(pv(p)[0] < .05)[IU], down=(pv(p)[1] < .05)[IU], rup=(pv(q)[0] < .05)[IU], rdown=(pv(q)[1] < .05)[IU], pois=np.minimum(*pv(q))[IU] * 2, pz=np.minimum(*pv(p))[IU] * 2)


def std(x):
    return (x - x.mean()) / (x.std() + 1e-9)


def scores(v, ok):
    s = {"count": v["count"][ok], "chance": v["chance"][ok], "graph": v["graph"][ok]}
    for w in W:
        s[f"chance + graph {w}"] = std(v["chance"][ok]) + w * std(v["graph"][ok]); s[f"chance + neighbours {w}"] = std(v["chance"][ok]) + w * std(v["nb"][ok])
    return s


def detect(C, n=20, **kw):
    O, E, m, N = C; rows = []
    for t in range(2, len(O)):
        V = [view(O[:, h], E[:, h], m[:, h], N[:, h], t, **kw) for h in (0, 1)]; ok = V[0]["ok"] & V[1]["ok"]
        for h in (0, 1):
            y = {k: V[1 - h][k][ok] for k in ("up", "down", "rup", "rdown")}
            rows.append(dict(t=t, half=h, method="any pair", hit=(y["up"].mean() + y["down"].mean()) / 2, raw=(y["rup"].mean() + y["rdown"].mean()) / 2, pairs=ok.sum()))
            for k, s in scores(V[h], ok).items():
                o = np.argsort(-s, kind="stable"); u, d = o[:n], o[-n:]
                rows.append(dict(t=t, half=h, method=k, hit=(y["up"][u].mean() + y["down"][d].mean()) / 2, raw=(y["rup"][u].mean() + y["rdown"][d].mean()) / 2, pairs=ok.sum()))
    return pd.DataFrame(rows)


def flip(x, rng, n=20000):
    x = np.asarray(x, float); s = rng.choice([-1, 1], (n, len(x))) @ x / len(x); b = rng.choice(x, (n, len(x))).mean(1)
    return dict(diff=x.mean(), low=np.quantile(b, .025), high=np.quantile(b, .975), p=(1 + (abs(s) >= abs(x.mean()) - 1e-12).sum()) / (n + 1), n=len(x))


def bh(p, q=.05):
    s = np.sort(p); k = np.flatnonzero(s <= q * np.arange(1, len(p) + 1) / len(p)); return p <= s[k[-1]] if len(k) else np.zeros(len(p), bool)


def alarms(O, E, m, N):
    O, E, m, N = (x.sum(1) for x in (O, E, m, N)); r = [0, 0, 0]
    for t in range(2, len(O)):
        v = view(O, E, m, N, t); ok = v["ok"]; r[0] += ok.sum(); r[1] += bh(v["pois"][ok]).sum(); r[2] += bh(v["pz"][ok]).sum()
    return r


def shuffle(M, wk, src, rng):
    """labels permuted among titles of the same week, source and number of topics, one topic slot at a time, so each title keeps its number of topics and each topic its total"""
    M = M.copy(); g = wk * 100 + src; deg = M.sum(1)
    for c in np.unique(g):
        i = np.flatnonzero((g == c) & (deg > 0)); r, k = np.nonzero(M[i]); k = rng.permutation(k)
        for _ in range(60):  # repair titles that drew the same topic twice
            key = r * K + k; o = np.argsort(key, kind="stable"); bad = o[1:][key[o][1:] == key[o][:-1]]
            if not len(bad):
                break
            j = rng.integers(0, len(k), len(bad)); 
            for a, b in zip(bad, j):
                k[a], k[b] = k[b], k[a]
        x = np.zeros((len(i), K), bool); x[r, k] = True; M[i] = x
    return M


def forecast(O, E, m, N):
    O, E, m, N = (x.sum(1) for x in (O, E, m, N)); T = len(O); F = []
    for t in range(2, T - 1):
        o0, e0 = O[t - 2:t].sum(0), E[t - 2:t].sum(0); s, s0 = strength(O[t], E[t]), strength(o0, e0); link = lambda j: poisson.sf(O[j] - 1, np.maximum(E[j], 1e-9)) < .05
        big = m[[t, t + 1]].min(0) >= 20; ok = np.outer(big, big) & (E[t] >= 1) & (E[t + 1] >= 1) & ~link(t); A = np.where(link(t) & (s > 0), s, 0); deg = np.log(2 + (A > 0).sum(0)); aa = (A / deg) @ A
        F.append(pd.DataFrame(dict(t=t, s=s[IU], s0=s0[IU], e=np.log(E[t][IU] + .5), e0=np.log(e0[IU] + .5), aa=aa[IU], lowr=low(s)[IU], y=link(t + 1)[IU]))[ok[IU]])
    F = pd.concat(F); rows = []
    for t in range(6, T - 1):
        a, b = F[F.t < t], F[F.t == t]; r = dict(t=t, pairs=len(b), base=b.y.mean())
        for k, c in (("counting", ["s", "s0", "e", "e0"]), ("graph only", ["aa", "lowr"]), ("counting + graph", ["s", "s0", "e", "e0", "aa", "lowr"])):
            z = StandardScaler().fit(a[c]); r[k] = average_precision_score(b.y, LogisticRegression(max_iter=500).fit(z.transform(a[c]), a.y).predict_proba(z.transform(b[c]))[:, 1])
        rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    OUT.mkdir(exist_ok=True); d, M, wk, half, src = load(sys.argv[1]); C = counts(M, wk, half, src); rng = np.random.default_rng(0)
    print(len(d), "titles;", (M.sum(1) > 0).mean().round(3), "with a topic;", (M.sum(1) > 1).mean().round(3), "with two or more"); np.savez_compressed(OUT / "counts.npz", together=C[0].astype(int), expected=C[1].round(3), topic=C[2].astype(int), titles=C[3].astype(int), names=NAMES)
    pd.DataFrame(dict(topic=NAMES, titles=M.sum(0))).sort_values("titles", ascending=False).to_csv(OUT / "topics.csv", index=False)
    D = detect(C); D.round(4).to_csv(OUT / "detect.csv", index=False); P = D.groupby(["t", "method"])[["hit", "raw"]].mean().unstack(); ts = sorted(D.t.unique()); tune, test = ts[:5], ts[5:]; pick = {}
    for f in ("graph", "neighbours"):
        pick[f] = max((f"chance + {f} {w}" for w in W), key=lambda c: P["hit"][c][tune].mean())
    show = ["any pair", "count", "chance", "graph", *pick.values()]; print("chosen", pick); print(P.loc[test].mean().unstack(0).loc[show].round(3)); print("tuning windows\n", P["hit"].loc[tune].mean().round(3))
    R = [dict(truth=v, contrast=f"{a} - {b}", **flip(P[v][a][test] - P[v][b][test], rng)) for v in ("hit", "raw") for a, b in ((pick["graph"], "chance"), (pick["neighbours"], "chance"), ("chance", "count"))]
    G = forecast(*C); G.round(4).to_csv(OUT / "forecast.csv", index=False); print(G.mean().round(3)); R += [dict(truth="forecast", contrast=f"{a} - {b}", **flip(G[a] - G[b], rng)) for a, b in (("counting + graph", "counting"), ("graph only", "counting"))]
    R = pd.DataFrame(R); R.round(4).to_csv(OUT / "tests.csv", index=False); print(R.round(4).to_string())
    with ProcessPoolExecutor(4) as ex:
        S = list(ex.map(one := __import__("shuffled").one, [(M, wk, half, src, s) for s in range(20)]))
    A = pd.DataFrame([dict(data="real", **dict(zip(("pairs", "count", "chance"), alarms(*C))))] + [dict(data="shuffled", **dict(zip(("pairs", "count", "chance"), s))) for s in S]); A.to_csv(OUT / "alarms.csv", index=False); print(A.groupby("data").mean().round(2))
