"""Not in the protocol: do three briefs with different theme orders cover more than three with the same order?"""
from itertools import combinations
from pathlib import Path
import sys
import pandas as pd
OUT = Path(__file__).resolve().parent / "out"
PRE = "order_luna_" if "luna" in sys.argv else "order_"
d = pd.read_csv(OUT / (PRE + "edges.csv")); rows = []
for N, x in d[d.cond == "blocks"].groupby("N"):
    W = x.pivot_table(index=["a", "b"], columns=["order", "seed"], values="kept").astype(float)
    o, A, u = W.columns.get_level_values(0), W.values > 0, {1: [], 2: [], 3: []}
    for c in combinations(range(A.shape[1]), 3):
        u[len({o[i] for i in c})].append(A[:, c].any(1).mean())
    rows.append(dict(N=N, one_brief=A.mean(), three_same_order=pd.Series(u[1]).mean(), three_different_orders=pd.Series(u[3]).mean()))
r = pd.DataFrame(rows).round(4); r.to_csv(OUT / (PRE + "merge_check.csv"), index=False); print(r)
