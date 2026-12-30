"""Threshold of the free embedding model, chosen on the PUBLISHED briefs only, before any new brief."""
from common import *
import pandas as pd
rows = []
C = [(s, g, r) for s in S for g in G for r in cell(s, g)["reps"]]
embed([l.lower().strip() for l in L0] + [l for s, g, r in C for l in r["g2s"]["labels"] + [x.lower().strip() for x in cell(s, g)["g1"]["labels"]]]); save_vectors()
for tau in [None] + [round(x, 2) for x in np.arange(.45, .90, .05)]:
    for s, g, r in C:
        L1, L2 = cell(s, g)["g1"]["labels"], r["g2s"]["labels"]; e1 = edge_set(cell(s, g)["g1"]["edges"]); e2 = edge_set(r["g2s"]["edges"]); b01 = stored_assign(cell(s, g)["m_g0_g1"]["ab"], 45)
        if tau is None:
            d, f, b = (stored_assign(r[k][w], 45) for k, w in (("m_g0_g2s", "ab"), ("m_g1_g2s", "ab"), ("m_g1_g2s", "ba")))
        else:
            d, f, b = match(L0, L2, tau), match(L1, L2, tau), match(L2, L1, tau)
        rows.append(dict(tau=tau or 0, s=s, g=g, N=s * g, rep=r["rep"], direct=coverage(E0, d, e2, len(L2)), through=coverage(E0, through(b01, f), e2, len(L2)), rec=transmission(e1, b, e2)[1], agree=np.mean(f == stored_assign(r["m_g1_g2s"]["ab"], 45))))
d = pd.DataFrame(rows); d.round(5).to_csv(OUT / "calibration.csv", index=False); pub = d[d.tau == 0]
m = d.groupby(["tau", "s", "N"])[["direct", "through", "rec", "agree"]].mean().reset_index()
for v in ("direct", "through", "rec"):
    t = m.pivot(index=["s", "N"], columns="tau", values=v); print(v, "mean |diff| to published measure of the same kind:", (t.sub(t[0], axis=0)).abs().mean().round(4).to_dict()); print({tau: [int(x.loc[x[v].idxmax(), "N"]) for _, x in y.groupby("s")] for tau, y in m.groupby("tau")})
print(m.groupby("tau").agree.mean().round(3).to_dict()); print(m[m.tau == 0].round(4).to_string())
