"""Not in the protocol: is the position effect already in the text, before extraction?
Share of within-theme source edges whose two labels are named in one sentence, by theme position."""
from explore2 import *
d = pd.read_csv(OUT / "order_edges.csv"); d = d[(d.cond == "blocks") & (d.position > 0)]
rows = []
for b in json.loads((OUT / "order_briefs.json").read_text(encoding="utf-8")):
    if b["cond"] != "blocks": continue
    x = d[(d.N == b["N"]) & (d.order == b["order"]) & (d.seed == b["seed"])]
    L = sorted(set(x.a) | set(x.b)); ix = {l: i for i, l in enumerate(L)}
    nm, co = comention(L, b["brief"])
    rows += [dict(N=b["N"], brief=(b["order"], b["seed"]), theme=t, position=p, named=(float(nm[ix[u]]) + float(nm[ix[v]])) / 2, comention=co[ix[u], ix[v]], kept=k)
             for u, v, t, p, k in zip(x.a, x.b, x.theme, x.position, x.kept)]
r = pd.DataFrame(rows).groupby(["N", "brief", "theme", "position"]).mean().reset_index().groupby(["N", "position"])[["named", "comention", "kept"]].mean()
save(r, "order_text_check.csv", True); print(r.round(3))
