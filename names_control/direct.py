"""ADDED after the results: the paper's own measure (G0 matched directly to G2), real names only. gpt-6.1-terra uses the paper's embeddings and threshold."""
from analyse import *
def show(z, v, n):
    q = z.pivot(index=["s", "rep"], columns="g", values=v); top = pd.Series({i: q.loc[i, PEAK[i[0]]] for i in q.index}); f = top - q[64]; m = z.groupby(["s", "N"])[v].mean().reset_index()
    out.append(dict(what=n, fall=f.mean(), relative=f.mean() / top.mean(), n=len(f), above=(f > 0).sum(), p=flip(f), peaks="/".join(str(int(u.loc[u[v].idxmax(), "N"])) for _, u in m.groupby("s")))); print(n); print(q.groupby("s").mean().round(4).to_string())
out = []; r = pd.read_csv(HERE.parent / "reproduction/out_rerun/scores.csv")
for c in ("published", "paper"):
    show(r[r["cond"] == c], "cov", {"published": "gpt-5-mini, published", "paper": "gpt-6.1-terra"}[c] + ", paper's embeddings")
X = [x for p in sorted(OUT.glob("briefs_*.json")) for x in json.loads(p.read_text(encoding="utf-8")) if x["arm"] == "true"]; rows = []
for x in X:
    L2, e2 = R.g2_of([dict(s=a, r=b, o=d) for a, b, d in x["triples"]])
    for tau in (.70, .75, .80): rows.append(dict(w=x["writer"], s=x["s"], g=x["g"], N=x["s"] * x["g"], rep=x["rep"], tau=tau, cov=coverage(E0, match(L0, L2, tau), e2, len(L2))))
d = pd.DataFrame(rows); d.round(5).to_csv(OUT / "direct.csv", index=False)
for (w, t), z in d.groupby(["w", "tau"]): show(z, "cov", f"{w}, free embeddings, {t}")
o = pd.DataFrame(out); o.round(5).to_csv(OUT / "direct_tests.csv", index=False); print(o.round(4).to_string())
