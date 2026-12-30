"""ADDED: same tests when a text entity can stand for one source name only (mutual best match). Usage: python second_corpus/strict.py DIR"""
import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from analyse import *
rows = []
for x in X:
    if x["corpus"] == "list": continue
    L1, e1, e0, b01 = parts(x); L2, e2 = R.g2_of([dict(s=a, r=b, o=c) for a, b, c in x["triples"]]); f, bk = match(L1, L2, .75), match(L2, L1, .75); one = np.where((f >= 0) & (np.r_[bk, -1][f] == np.arange(len(f))), f, -1)
    rows.append(dict(corpus=x["corpus"], writer=x["writer"], s=x["s"], g=x["g"], rep=x["rep"], loose=coverage(e0, through(b01, f), e2, len(L2)), strict=coverage(e0, through(b01, one), e2, len(L2)), shared=1 - len(set(f[f >= 0])) / max(1, (f >= 0).sum())))
q = pd.DataFrame(rows); q.round(5).to_csv(OUT2 / "strict.csv", index=False); T = []
for (c, w), y in q.groupby(["corpus", "writer"]):
    r = dict(corpus=c, writer=w)
    for v in ("loose", "strict"):
        z = y.pivot(index=["s", "rep"], columns="g", values=v); k = z[64] - z[16]; r |= {v: k.mean() / z[16].mean(), "p_" + v: flip(k)}
        r["rise_" + v] = flip(z[16] - z[4]) if (z[16] - z[4]).mean() > 0 else 9
    r["shared64"] = y[y.g == 64].shared.mean(); r["best_strict"] = y.groupby("g").strict.mean().idxmax(); T.append(r)
t = pd.DataFrame(T); t.round(5).to_csv(OUT2 / "tests_strict.csv", index=False); print(t.round(4).to_string()); print(q.groupby(["corpus", "writer", "g"]).strict.mean().unstack().round(4).to_string())
