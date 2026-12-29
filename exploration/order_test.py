"""Order test described in PROTOCOL_order.md.
Usage: python exploration/order_test.py mock | run | analyse [luna]     luna: briefs written by the small model
"""
import importlib.util
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reproduction"))
import rerun_tnl as R

OUT = HERE / "out"
LUNA = "luna" in sys.argv
PRE = "order_luna_" if LUNA else "order_"
if LUNA:                       # a second copy of the module, so that each model keeps its own name and prices
    spec = importlib.util.spec_from_file_location("rerun_writer", R.__file__)
    W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
    W.MODEL, W.PRICE_IN, W.PRICE_OUT = "gpt-6-luna", 0.10, 0.50
ORDERS = [[0, 1, 3, 2], [1, 2, 0, 3], [2, 3, 1, 0], [3, 0, 2, 1]]


def graph(P, g):
    G = P[f"data/s4g{g}.json"]["g1"]; lab = [x.lower().strip() for x in G["labels"]]
    first = {}; can = [first.setdefault(l, i) for i, l in enumerate(lab)]
    return G["labels"], G["theme"], sorted(R.edge_set([(can[a], can[b]) for a, b, *_ in G["edges"]])), sorted(first.values())


def build(P, g, cond, order, seed):
    L, th, E, V = graph(P, g)
    rng = np.random.default_rng([g, seed, order if order is not None else 9])
    V, E = [V[i] for i in rng.permutation(len(V))], [E[i] for i in rng.permutation(len(E))]
    names = [0, 1, 2, 3]
    if cond == "blocks":
        names = ORDERS[order]; pos = {t: i for i, t in enumerate(names)}
        V.sort(key=lambda v: pos.get(th[v], 9))
        E.sort(key=lambda e: min(pos.get(th[e[0]], 9), pos.get(th[e[1]], 9)))
    else:
        names = [int(x) for x in rng.permutation(4)]
    text = (f"This knowledge graph spans: {', '.join(R.THEME[t] for t in names)}. NODES are variables/entities; "
            f"EDGES are the stated relationships. Using ONLY this graph, {R.TASK['paper']}\n\n"
            f"NODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n"
            + "\n".join(f"{L[a]} --influences--> {L[b]}" for a, b in E)
            + f'\n\nReturn JSON: {{"brief": "{R.SIZE["paper"]}"}}')
    return text, L, th, E


def one(api, writer, P, job):
    g, cond, order, seed = job
    text, L, th, E = build(P, g, cond, order, seed)
    tag = f"order_{cond}_g{g}_o{order}_s{seed}"
    w = writer.chat(R.BRIEF_SYS["paper"], text, tag); brief = str(R.parse(w).get("brief", ""))
    x = api.chat(R.EXTRACT_SYS, R.extract_prompt(brief), "x_" + tag)
    tr = R.parse(x).get("triples") or []
    L2, e2 = R.g2_of(tr)
    V1, V2 = api.embed([l.lower().strip() for l in L]), api.embed(L2)
    back = R.assign(V2, V1)
    kept = R.edge_set([(back[a], back[b]) for a, b in e2 if back[a] >= 0 and back[b] >= 0])
    ok = bool(tr) and w["finish"] == "stop" and x["finish"] == "stop"
    rows = [dict(N=4 * g, cond=cond, order=order, seed=seed, ok=ok, rank=i / len(E), a=L[a], b=L[b],
                 theme=th[a] if th[a] == th[b] else -1,
                 position=ORDERS[order].index(th[a]) + 1 if cond == "blocks" and th[a] == th[b] else 0,
                 kept=(a, b) in kept) for i, (a, b) in enumerate(E)]
    return rows, dict(N=4 * g, cond=cond, order=order, seed=seed, ok=ok, words=len(brief.split()), brief=brief, triples=tr)


def run(mock):
    P = R.load()
    if mock:
        api, out = R.Mock(), Path(tempfile.mkdtemp()); writer = api
    elif LUNA:
        a, b = HERE / "order_cache/luna_extract", HERE / "order_cache/luna_write"
        a.mkdir(parents=True, exist_ok=True); b.mkdir(exist_ok=True)
        api, writer, out = R.Api(a, 1.8), W.Api(b, 0.2), OUT
    else:
        cache = HERE / "order_cache"; cache.mkdir(exist_ok=True); api, out = R.Api(cache, 2.0), OUT; writer = api
    js = [(g, "blocks", o, s) for s in range(3) for o in range(4) for g in (32, 64)] + \
         [(g, "mixed", None, s) for s in range(6) for g in (32, 64)]
    api.embed([l.lower().strip() for g in (32, 64) for l in graph(P, g)[0]])
    rows, briefs = [], []
    with ThreadPoolExecutor(5) as ex:
        for j, f in [(j, ex.submit(one, api, writer, P, j)) for j in js]:
            try:
                r, b = f.result(); rows += r; briefs.append(b)
            except Exception as e:
                print("failed", j, type(e).__name__, str(e)[:150])
    pd.DataFrame(rows).to_csv(out / (PRE + "edges.csv"), index=False)
    (out / (PRE + "briefs.json")).write_text(json.dumps(briefs, ensure_ascii=False), encoding="utf-8")
    print(len(briefs), "of", len(js), "briefs, incomplete", sum(not b["ok"] for b in briefs), f"${api.spent + (writer.spent if writer is not api else 0):.2f}")
    analyse(out)


def analyse(out):
    d = pd.read_csv(out / (PRE + "edges.csv")); d = d[d.ok]; rng = np.random.default_rng(0); res = []
    O = np.array([[o.index(t) for t in range(4)] for o in ORDERS])            # order x theme -> position
    for N, x in d[(d.cond == "blocks") & (d.theme >= 0)].groupby("N"):
        T = x.pivot_table(index=["order", "seed"], columns="theme", values="kept")
        C = (T - T.mean()).values; o = T.index.get_level_values("order").values.astype(int)
        def con(o, p):
            m = O[o] == p
            return C[m].mean() - C[~m].mean()
        r = dict(N=N, briefs=len(T), **{f"pos{p}": x[x.position == p].groupby(["order", "seed", "theme"]).kept.mean().mean() for p in (1, 2, 3, 4)},
                 **{f"theme{t+1}": T[t].mean() for t in range(4)})
        for n, p in (("first", 0), ("last", 3)):
            obs = con(o, p); nul = np.array([con(rng.permutation(o), p) for _ in range(10000)])
            boot = [con_b(C, O, o, p, rng) for _ in range(2000)]
            r.update({n: obs, n + "_p": np.mean(np.abs(nul) >= abs(obs) - 1e-12), n + "_lo": np.nanpercentile(boot, 2.5), n + "_hi": np.nanpercentile(boot, 97.5)})
        res.append(r)
    r = pd.DataFrame(res); r.round(4).to_csv(out / (PRE + "summary.csv"), index=False); print(r.round(3).T.to_string())
    m = d[d.cond == "mixed"].copy(); m["third"] = (m["rank"] * 3).astype(int) + 1
    b = m.groupby(["N", "seed", "third"]).kept.mean().unstack()
    print("\nmixed, recall by third of the edge list, per brief\n", b.round(3).to_string()); b.round(4).to_csv(out / (PRE + "mixed_thirds.csv"))
    t = d.groupby(["N", "cond", "order", "seed"], dropna=False).kept.mean().groupby(["N", "cond"]).agg(["mean", "std", "size"])
    print("\ntotal recall\n", t.round(3)); t.round(4).to_csv(out / (PRE + "total_recall.csv"))


def con_b(C, O, o, p, rng):
    i = rng.integers(0, len(o), len(o)); m = O[o[i]] == p
    return C[i][m].mean() - C[i][~m].mean()


if __name__ == "__main__":
    {"mock": lambda: run(True), "run": lambda: run(False), "analyse": lambda: analyse(OUT)}[sys.argv[1]]()
