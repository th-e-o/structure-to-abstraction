"""Published scores without the artificial connectors (inferred, 2 to 4 themes: with one theme the rule cannot be applied). No call."""
from common import *
import networkx as nx, pandas as pd
rows = []
for s in (2, 3, 4):
    for g in G:
        c = cell(s, g); th = c["g1"]["theme"]; e1 = edge_set(c["g1"]["edges"]); H = nx.Graph(); H.add_nodes_from(range(len(th))); H.add_edges_from(e1); d = dict(H.degree())
        top = {t: max((v for v in H if th[v] != t), key=lambda v: d[v]) for t in set(th)}
        con = {tuple(sorted(e)) for e in nx.bridges(H)}; con = {(a, b) for a, b in con if th[a] != th[b] and (top[th[a]] == b or top[th[b]] == a)}
        for r in c["reps"]:
            e2 = edge_set(r["g2s"]["edges"]); b = stored_assign(r["m_g1_g2s"]["ba"], 45); f = stored_assign(r["m_g0_g2s"]["ab"], 45); n = len(r["g2s"]["labels"])
            kept = {(x, y) for x, y in e2 if b[x] < 0 or b[y] < 0 or tuple(sorted((b[x], b[y]))) not in con}
            rows.append(dict(s=s, N=s * g, edges=len(e1), connectors=len(con), rec_all=transmission(e1, b, e2)[1], rec_real=transmission(e1 - con, b, e2)[1], rec_con=transmission(con, b, e2)[1] if con else np.nan, g0_all=coverage(E0, f, e2, n), g0_without=coverage(E0, f, kept, n)))
d = pd.DataFrame(rows).groupby(["s", "N"]).mean(); d.round(5).to_csv(OUT / "connectors.csv"); print(d.round(4).to_string())
for v in ("rec_all", "rec_real", "g0_all", "g0_without"): print(v, {s: int(x[v].idxmax()[1]) for s, x in d.groupby(level=0)})
