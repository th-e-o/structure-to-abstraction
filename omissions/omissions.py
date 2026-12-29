"""Which relations do the briefs omit? Analysis described in PROTOCOL.md. No API call.
Usage: python omissions/omissions.py [prefix]      prefix of the order-test files, default order_
"""
import json
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "exploration"), str(HERE.parent / "reproduction")]
import explore as X                                        # noqa: E402
import order_test as T                                     # noqa: E402
from explore2 import comention                             # noqa: E402

OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
PROPS = ["central", "corroborated", "cross", "redundant"]
E0 = set(map(tuple, X.E0.tolist()))


def features(g):
    L, th, E, V = T.graph(X.P, g)
    G = nx.Graph(E); d = dict(G.degree()); br = {tuple(sorted(e)) for e in nx.bridges(G)}
    top = {t: max((v for v in V if th[v] != t), key=lambda v: d[v]) for t in range(4)}
    m = X.assign(X.cell(4, g)["m_g0_g1"]["ba"])
    f = pd.DataFrame([dict(
        i=a, j=b, a=L[a], b=L[b], ta=th[a], tb=th[b], dmin=min(d[a], d[b]), dmax=max(d[a], d[b]),
        central=(np.log2(d[a]) + np.log2(d[b])) / 2,
        corroborated=int(m[a] >= 0 and m[b] >= 0 and tuple(sorted((m[a], m[b]))) in E0),
        cross=int(th[a] != th[b]), redundant=int(bool(set(G[a]) & set(G[b]))),
        connector=int((a, b) in br and th[a] != th[b] and (top[th[a]] == b or top[th[b]] == a))) for a, b in E])
    return f, L, V


def order_data(pre, g, f, L):
    """One row per relation and brief."""
    d = pd.read_csv(T.HERE / "out" / f"{pre}edges.csv"); d = d[(d.N == 4 * g) & d.ok].copy()
    B = [b for b in json.loads((T.HERE / "out" / f"{pre}briefs.json").read_text(encoding="utf-8")) if b["N"] == 4 * g and b["ok"]]
    key = lambda c, o, s: (c, -1 if o is None or o != o else int(o), int(s))
    d["brief"] = [str(key(*k)) for k in zip(d.cond, d.order, d.seed)]
    first = {}
    for i, l in enumerate(L):
        first.setdefault(l, i)
    # labels are unique after lower-casing except for case variants, so match on the lower-cased pair
    low = {}
    for a, b, i, j in zip(f.a, f.b, f.i, f.j):
        low[frozenset((a.lower().strip(), b.lower().strip()))] = (i, j)
    ij = [low[frozenset((a.lower().strip(), b.lower().strip()))] for a, b in zip(d.a, d.b)]
    d["i"], d["j"] = zip(*ij)
    text = {str(key(b["cond"], b["order"], b["seed"])): b["brief"] for b in B}
    return finish(d[["brief", "i", "j", "rank", "kept"]], f, L, text), text


def published_data(g, f, L):
    c = X.cell(4, g); lab = [x.lower().strip() for x in L]; first = {}
    can = [first.setdefault(l, i) for i, l in enumerate(lab)]
    pos = {}
    for n, (a, b) in enumerate(c["g1"]["edges"]):
        pos.setdefault(tuple(sorted((can[a], can[b]))), n / len(c["g1"]["edges"]))
    rows, text = [], {}
    for r in c["reps"]:
        k = X.eset([(can[a], can[b]) for a, b in X.pairs(r)]); text[str(r["rep"])] = r["brief"]
        rows += [dict(brief=str(r["rep"]), i=i, j=j, rank=pos[i, j], kept=(i, j) in k) for i, j in zip(f.i, f.j)]
    return finish(pd.DataFrame(rows), f, L, text), text


def finish(d, f, L, text):
    d = d.merge(f, on=["i", "j"], validate="many_to_one"); d["kept"] = d.kept.astype(float)
    co, nm = np.zeros(len(d)), np.zeros(len(d))
    for b, t in text.items():
        n, c = comention(L, t); m = (d.brief == b).values
        co[m] = c[d.i[m], d.j[m]]; nm[m] = n[d.i[m]].astype(int) + n[d.j[m]]
    d["text"], d["ends_named"] = co, nm
    return d


def design(d, props):
    Z = [d[p].astype(float).values for p in props] + [d["rank"].values, d["rank"].values ** 2]
    # number of ends in each theme (0, 1 or 2): one column dropped, brief dummies hold the constant
    Z += [((d.ta == t).astype(float) + (d.tb == t)).values for t in (1, 2, 3)]
    Z = np.column_stack(Z); g = pd.factorize(d.brief)[0]
    dem = lambda A: A - np.stack([np.bincount(g, A[:, k]) / np.bincount(g) for k in range(A.shape[1])], 1)[g]
    return dem(Z), dem


def fit(d, props, y="kept"):
    """OLS with brief effects and standard errors clustered on both ends of each relation."""
    Z, dem = design(d, props); Y = dem(d[[y]].values.astype(float))[:, 0]
    inv = np.linalg.pinv(Z.T @ Z); b = inv @ Z.T @ Y; s = Z * (Y - Z @ b)[:, None]
    e = pd.factorize(pd.Series(list(zip(d.i, d.j))))[0]
    S = np.stack([np.bincount(e, s[:, k]) for k in range(s.shape[1])], 1)     # score per relation
    first = pd.Series(range(len(d))).groupby(e).first().values
    ends = pd.unique(np.r_[d.i.values[first], d.j.values[first]]); ix = {n: k for k, n in enumerate(ends)}
    N = np.zeros((len(ends), S.shape[1]))
    np.add.at(N, [ix[n] for n in d.i.values[first]], S); np.add.at(N, [ix[n] for n in d.j.values[first]], S)
    V = inv @ (N.T @ N - S.T @ S) @ inv                    # pairs sharing an end, each counted once
    H = inv @ (S.T @ S) @ inv                              # clustered on the relation only
    se = np.sqrt(np.maximum(np.diag(V), np.diag(H)))       # never below the simpler one
    t = b / se; p = 2 * stats.t.sf(np.abs(t), len(ends) - 1)
    return pd.DataFrame(dict(prop=props, effect=b[:len(props)], se=se[:len(props)], p=p[:len(props)]))


def tests(name, d):
    real, rows = d[d.connector == 0], []
    def add(model, x, props, y):
        r = fit(x, props, y); r.insert(0, "measure", y); r.insert(0, "model", model); rows.append(r)
    for y in ("kept", "text"):
        add("joint", real, PROPS, y); add("connector", d, ["connector"], y)
        for p in PROPS:
            add("alone", real, [p], y)
        add("ends", real, ["log_dmin", "log_dmax"], y)
        hub = pd.concat([real.i, real.j]).value_counts().index[0]
        add("joint, no top hub", real[(real.i != hub) & (real.j != hub)], PROPS, y)
    r = pd.concat(rows); r.insert(0, "data", name); return r


def rates(name, d):
    real = d[d.connector == 0].copy()
    real["degree_low_end"] = pd.cut(real.dmin, [0, 1, 2, 4, 99], labels=["1", "2", "3-4", "5+"]).astype(str)
    real["degree_high_end"] = pd.cut(real.dmax, [0, 5, 10, 20, 99], labels=["1-5", "6-10", "11-20", "21+"]).astype(str)
    rows = []
    for p in ("corroborated", "cross", "redundant", "degree_low_end", "degree_high_end"):
        for v, x in real.groupby(p):
            rows.append(dict(data=name, prop=p, value=v, relations=len(x.groupby(["i", "j"])), kept=x.kept.mean(), text=x.text.mean()))
    for v, x in d.groupby("connector"):
        rows.append(dict(data=name, prop="connector", value=v, relations=len(x.groupby(["i", "j"])), kept=x.kept.mean(), text=x.text.mean()))
    return rows


def structure(name, d, rng, draws=200):
    """Are the ends of a lost relation still joined within two steps by what was kept?"""
    out = []
    real = d[d.connector == 0]
    for b, x in real.groupby("brief"):
        i, j, k = x.i.values, x.j.values, x.kept.values > 0
        s = pd.factorize(pd.Series(list(zip(x.ta, x.tb, (x["rank"] * 3).astype(int)))))[0]
        n = max(i.max(), j.max()) + 1
        def near(k):
            A = np.zeros((n, n), np.float32); A[i[k], j[k]] = A[j[k], i[k]] = 1
            two = (A @ A)[i[~k], j[~k]] > 0
            G = nx.Graph(zip(i[k], j[k])); c = {v: q for q, w in enumerate(nx.connected_components(G)) for v in w}
            joined = np.mean([c.get(u, -1) == c.get(v, -2) for u, v in zip(i[~k], j[~k])])
            return two.mean(), joined, len(c) / len(set(i) | set(j))
        sim = []
        for _ in range(draws):
            q = k.copy()
            for t in range(s.max() + 1):
                m = np.where(s == t)[0]; q[m] = k[rng.permutation(m)]
            sim.append(near(q))
        o, c = near(k), np.mean(sim, 0)
        out.append(dict(data=name, brief=b, lost=int((~k).sum()), two_steps=o[0], two_steps_control=c[0], joined=o[1],
                        joined_control=c[1], entities=o[2], entities_control=c[2]))
    return out


def silence(name, d):
    x = d[(d.connector == 0) & (d.kept == 0)]
    return dict(data=name, lost=len(x), both_ends_named=(x.ends_named == 2).mean(), one_end=(x.ends_named == 1).mean(),
                no_end=(x.ends_named == 0).mean(), same_sentence=x.text.mean(), corroborated=x.corroborated.mean())


def repeatability(name, d, rng, draws=2000):
    """Keep rate per relation against a world where only brief, position and theme matter."""
    real = d[d.connector == 0]; n = real.brief.nunique()
    Z, _ = design(real, []); D = pd.get_dummies(real.brief).values.astype(float); A = np.column_stack([D, Z])
    p = np.clip(A @ np.linalg.lstsq(A, real.kept.values, rcond=None)[0], .001, .999)
    e = pd.factorize(pd.Series(list(zip(real.i, real.j))))[0]
    rate = lambda y: np.bincount(e, y) / n
    o = rate(real.kept.values); sim = np.array([rate((rng.random(len(p)) < p).astype(float)) for _ in range(draws)])
    st = lambda r: np.array([(r == 0).mean(-1), (r == 1).mean(-1), r.std(-1)])
    c = st(sim).mean(1); q = st(o)
    f = real.drop_duplicates(["i", "j"])[["a", "b", "ta", "tb", "dmin", "dmax", "corroborated", "cross", "redundant"]].copy()
    f["keep_rate"] = o; f.insert(0, "data", name)
    return dict(data=name, briefs=n, relations=len(o), never=q[0], never_control=c[0], always=q[1], always_control=c[1],
                sd=q[2], sd_control=c[2]), f


def main(pre="order_"):
    rng = np.random.default_rng(0); R = {k: [] for k in ("tests", "rates", "structure", "silence", "repeatability", "relations")}
    for g in (32, 64):
        f, L, V = features(g); sets = [(f"{pre}{4*g}", order_data(pre, g, f, L)[0])]
        if pre == "order_":
            sets.append((f"published_{4*g}", published_data(g, f, L)[0]))
        for name, d in sets:
            d["log_dmin"], d["log_dmax"] = np.log2(d.dmin), np.log2(d.dmax)
            R["tests"].append(tests(name, d)); R["rates"] += rates(name, d); R["structure"] += structure(name, d, rng)
            R["silence"].append(silence(name, d)); a, b = repeatability(name, d, rng); R["repeatability"].append(a); R["relations"].append(b)
    pd.set_option("display.width", 200); pd.set_option("display.max_rows", 500)
    tag = "" if pre == "order_" else pre
    for k, v in R.items():
        r = pd.concat(v) if isinstance(v[0], pd.DataFrame) else pd.DataFrame(v)
        r.round(5).to_csv(OUT / f"{tag}{k}.csv", index=False)
        if k == "structure":
            r = r.drop(columns="brief").groupby("data").mean()
        if k != "relations":
            print(f"\n{k}\n", r.round(3).to_string())


if __name__ == "__main__":
    main(*sys.argv[1:2])
