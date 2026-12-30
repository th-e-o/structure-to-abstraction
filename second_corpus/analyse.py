"""Scores and tests of PROTOCOL.md. Usage: python second_corpus/analyse.py DIR"""
from run import *
import itertools, pandas as pd

d_ = sys.argv[1]; D = icews(d_); EI = np.array(D["E"]); pos = {v: i for i, v in enumerate(sorted({v for e in D["E"] for v in e}))}; EI = np.array([(pos[a], pos[b]) for a, b in D["E"]])


def flip(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]; z = np.array(list(itertools.product([-1, 1], repeat=len(v)))); return (abs(z @ v) >= abs(v.sum()) - 1e-12).mean()


def parts(x):
    """Source labels, source edges, G0 edges, G0 node -> G1 node."""
    s, g = x["s"], x["g"]
    if x["corpus"] == "paper":
        c = cell(s, g); return c["g1"]["labels"], edge_set(c["g1"]["edges"]), E0, stored_assign(c["m_g0_g1"]["ab"], 45)
    c = D["cells"][s, g]; b = np.full(len(pos), -1); b[[pos[v] for v in c["ids"]]] = np.arange(len(c["ids"])); return c["labels"], edge_set(c["edges"]), EI, b


X = [x for p in sorted(OUT2.glob("briefs_*.json")) for x in json.loads(p.read_text(encoding="utf-8"))]
X += [x | dict(corpus="paper") for p in sorted((HERE2.parent / "names_control/out").glob("briefs_*.json")) for x in json.loads(p.read_text(encoding="utf-8")) if x["arm"] == "true" and x["rep"] < 3]
bad = [x for x in X if not x["triples"]]; X = [x for x in X if x["triples"]]; print(len(X), "read,", len(bad), "missing", [(x["corpus"], x["writer"], x["s"], x["g"]) for x in bad])
embed([t for x in X for t in R.g2_of([dict(s=a, r=b, o=c) for a, b, c in x["triples"]])[0] + [l.lower().strip() for l in parts(x)[0]]]); rows = []
for x in X:
    L1, e1, e0, b01 = parts(x); L2, e2 = R.g2_of([dict(s=a, r=b, o=c) for a, b, c in x["triples"]]); f, b = match(L1, L2, .75), match(L2, L1, .75); _, rec, prec = transmission(e1, b, e2)
    rows.append(dict(corpus=x["corpus"], writer=x["writer"], s=x["s"], g=x["g"], N=x["s"] * x["g"], rep=x["rep"], words=len(x["brief"].split()), g1_edges=len(e1), g2_edges=len(e2), recovery=coverage(e0, through(b01, f), e2, len(L2)), ceiling=coverage(e0, b01, e1, len(L1)), survival=rec, precision=prec))
d = pd.DataFrame(rows); d.round(5).to_csv(OUT2 / "scores.csv", index=False); T = []
print(d[d.corpus == "list"][["N", "words", "g1_edges", "g2_edges", "survival", "precision"]].round(3).to_string()); d = d[d.corpus != "list"]
for v in ("recovery", "survival"): print("\n" + v); print(d.pivot_table(index=["corpus", "writer"], columns="g", values=v).round(4).to_string())
print("\nceiling"); print(d.pivot_table(index="corpus", columns="g", values="ceiling").round(4).to_string()); print("\nfour themes"); print(d[d.s == 4].pivot_table(index=["corpus", "writer"], columns="N", values="recovery").round(4).to_string())
for (c, w), y in d.groupby(["corpus", "writer"]):
    q, z = (y.pivot(index=["s", "rep"], columns="g", values=v) for v in ("recovery", "survival")); m = y.groupby(["s", "N"]).recovery.mean().reset_index(); pk = "/".join(str(int(u.loc[u.recovery.idxmax(), "N"])) for _, u in m.groupby("s"))
    for n, v, base in (("rise", q[16] - q[4], q[4]), ("fall", q[16] - q[64], q[16]), ("survival", z[16] - z[64], z[16])):
        T.append(dict(corpus=c, writer=w, test=n, diff=v.mean(), relative=v.mean() / base.mean(), n=v.notna().sum(), above=(v > 0).sum(), p=flip(v), peaks=pk))
t = pd.DataFrame(T); t.round(5).to_csv(OUT2 / "tests.csv", index=False); print("\n", t.round(4).to_string())
