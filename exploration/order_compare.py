"""Compares the position effect between the two brief-writing models (PROTOCOL_order.md, second model)."""
from pathlib import Path
import numpy as np
import pandas as pd
import order_test as T

OUT, rng, rows = Path(__file__).resolve().parent / "out", np.random.default_rng(0), []
O = np.array([[o.index(t) for t in range(4)] for o in T.ORDERS])


def load(pre):
    d = pd.read_csv(OUT / f"{pre}edges.csv"); return d[d.ok & (d.cond == "blocks") & (d.theme >= 0)]


a, b = load("order_"), load("order_luna_")
for N in (128, 256):
    X = []
    for d in (a, b):
        t = d[d.N == N].pivot_table(index=["order", "seed"], columns="theme", values="kept")
        X.append(((t - t.mean()).values, t.index.get_level_values("order").values.astype(int)))
    for name, p in (("first", 0), ("last", 3)):
        con = lambda C, o: C[O[o] == p].mean() - C[O[o] != p].mean()
        boot = []
        for _ in range(5000):
            v = []
            for C, o in X:
                i = rng.integers(0, len(o), len(o)); v.append(con(C[i], o[i]))
            boot.append(v[1] - v[0])
        rows.append(dict(N=N, contrast=name, terra=con(*X[0]), luna=con(*X[1]), difference=con(*X[1]) - con(*X[0]),
                         lo=np.nanpercentile(boot, 2.5), hi=np.nanpercentile(boot, 97.5)))
r = pd.DataFrame(rows).round(4); r.to_csv(OUT / "order_compare.csv", index=False); print(r.to_string())
