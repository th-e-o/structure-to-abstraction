"""ADDED after the results, exploratory: is the missing fall of qwen35 due to the measure? Leak at the largest size, ceiling, earlier models."""
from analyse import *
d = pd.read_csv(OUT / "scores.csv"); T = []
def tests(z, v, name):
    q = z.pivot(index=["s", "rep"], columns="g", values=v); top = pd.Series({i: q.loc[i, PEAK[i[0]]] for i in q.index}); f = top - q[64]; m = z.groupby(["s", "N"])[v].mean().reset_index()
    T.append(dict(what=name, measure=v, fall=f.mean(), relative=f.mean() / top.mean(), n=f.notna().sum(), above=(f > 0).sum(), p=flip(f), last_step=(q[32] - q[64]).mean(), p_last=flip(q[32] - q[64]), peaks="/".join(str(int(u.loc[u[v].idxmax(), "N"])) for _, u in m.groupby("s"))))
for (w, a), z in d.groupby(["writer", "arm"]):
    for v in ("through", "through_exact", "rec"): tests(z, v, w + " " + a)
rows = []
for s in S:
    for g in G:
        c = cell(s, g); b01 = stored_assign(c["m_g0_g1"]["ab"], 45); ceil = coverage(E0, b01, edge_set(c["g1"]["edges"]), len(c["g1"]["labels"]))
        for r in c["reps"]:
            rows.append(dict(src="published", s=s, g=g, N=s * g, rep=r["rep"], ceiling=ceil, through=coverage(E0, through(b01, stored_assign(r["m_g1_g2s"]["ab"], 45)), edge_set(r["g2s"]["edges"]), len(r["g2s"]["labels"]))))
old = [x for x in json.loads((HERE.parent / "reproduction/out_rerun/graphs.json").read_text()) if x["cond"] == "paper"]; X = [(x, *R.g2_of(x["triples"])) for x in old]; embed([t for _, L, _ in X for t in L])
for x, L2, e2 in X:
    c = cell(x["s"], x["g"]); rows.append(dict(src="gpt-6.1-terra", s=x["s"], g=x["g"], N=x["s"] * x["g"], rep=x["rep"], through=coverage(E0, through(stored_assign(c["m_g0_g1"]["ab"], 45), match(c["g1"]["labels"], L2, .75)), e2, len(L2))))
o = pd.DataFrame(rows); o.round(5).to_csv(OUT / "earlier_models.csv", index=False)
for n, z in o.groupby("src"): tests(z, "through", n)
t = pd.DataFrame(T); t.round(5).to_csv(OUT / "tests_added.csv", index=False); print(t.round(4).to_string())
print(o.pivot_table(index=["src", "s"], columns="g", values="through").round(4).to_string()); print("ceiling\n", o.pivot_table(index="s", columns="g", values="ceiling").round(4).to_string())
z = d[d.leak.notna()]; print(z.groupby(["writer", "g"])[["leak", "leak_chance"]].mean().round(4).to_string()); print(z[(z.g == 64) & (z.s == 4)][["writer", "rep", "leak", "leak_chance"]].round(4).to_string()); print(d.pivot_table(index=["writer", "arm"], columns="g", values="g2_edges").round(0).to_string()); print(d.pivot_table(index=["writer", "arm"], columns="g", values="prec").round(2).to_string())
