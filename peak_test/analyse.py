"""Tests of PROTOCOL.md. Usage: python peak_test/analyse.py DIR [FIGURE]"""
from base import *
import itertools
D = graphs(sys.argv[1]); P_ = pd.read_csv(OUT3 / "predictions.csv"); X = [x for w in WRITERS for x in json.loads((OUT3 / f"briefs_{w}.json").read_text(encoding="utf-8"))]; ok = [x for x in X if x["triples"]]; print(len(X), "briefs", len(X) - len(ok), "missing")
embed([t for x in ok for t in R.g2_of([dict(s=a, r=b, o=c) for a, b, c in x["triples"]])[0] + [l.lower().strip() for l in D["cells"][x["s"], x["g"]]["labels"]]]); rows = []
for x in ok:
    s, g = x["s"], x["g"]; c = D["cells"][s, g]; b = back(D, s, g); L1, e1 = c["labels"], edge_set(c["edges"]); L2, e2 = R.g2_of([dict(s=a, r=b_, o=o) for a, b_, o in x["triples"]]); f, bk = match(L1, L2, .75), match(L2, L1, .75); sv = transmission(e1, bk, e2)[1]
    for ref, e0 in D["refs"].items():
        cov = coverage(e0, b, e1, len(L1)); rec = coverage(e0, through(b, f), e2, len(L2)); rows.append(dict(ref=ref, writer=x["writer"], s=s, g=g, rep=x["rep"], edges=len(e1), words=len(x["brief"].split()), coverage=cov, survival=sv, recovery=rec, kept_in_ref=rec / cov))
d = pd.DataFrame(rows); d.round(5).to_csv(OUT3 / "scores.csv", index=False)
flip = lambda v: (abs(np.array(list(itertools.product([-1, 1], repeat=len(v)))) @ v) >= abs(v.sum()) - 1e-12).mean()
o = d.groupby(["ref", "writer", "g"])[["recovery", "coverage", "survival", "kept_in_ref"]].mean(); p = P_.groupby(["ref", "writer", "g"])[["recovery", "survival"]].mean(); own = dict(deepseek=.064, gemma=-.516, mistral=-.308, qwen35=.001); T = []
for ref in ("broad", "strong"):
    for w in WRITERS:
        a, q = o.loc[ref, w], p.loc[ref, w]; y = d[(d.ref == ref) & (d.writer == w)].pivot(index=["s", "rep"], columns="g", values="recovery"); lr = lambda z: np.log(z[64] / z[16]); v = (y[64] - y[16]).dropna().values
        T.append(dict(ref=ref, writer=w, predicted=q.recovery[64] / q.recovery[16] - 1, observed=a.recovery[64] / a.recovery[16] - 1, p=flip(v), best_pred=q.recovery.idxmax(), best_obs=a.recovery.idxmax(), err=abs(lr(a.recovery) - lr(q.recovery)), err_own=abs(lr(a.recovery) - np.log(1 + own[w])), err_cov=abs(lr(a.recovery) - lr(a.coverage))))
t = pd.DataFrame(T); t["right_sign"] = np.sign(t.predicted) == np.sign(t.observed); t["steps"] = abs(np.log2(t.best_pred / t.best_obs)); t["steps_fixed8"] = abs(np.log2(8 / t.best_obs)); t.round(4).to_csv(OUT3 / "tests.csv", index=False); print(t.round(3).to_string())
big = t[abs(t.predicted) > .15]; print("1. sign", int(big.right_sign.sum()), "of", len(big)); print("2. errors: explanation %.3f, own past %.3f, coverage %.3f" % (t.err.mean(), t.err_own.mean(), t.err_cov.mean())); print("3. best size within one step", int((t.steps <= 1).sum()), "of 8, mean steps %.2f against %.2f for a fixed optimum" % (t.steps.mean(), t.steps_fixed8.mean()))
print(o.recovery.unstack().round(4).to_string()); print(p.recovery.unstack().round(4).to_string()); u = d[d.ref == "broad"].groupby(["writer", "s", "g"]).survival.mean() - P_[P_.ref == "broad"].set_index(["writer", "s", "g"]).survival; print("survival: mean abs error %.3f, by size" % abs(u).mean(), u.groupby("g").mean().round(3).to_dict(), u.groupby("writer").mean().round(3).to_dict())
print("kept: reference links / all source links"); print(o.kept_in_ref.unstack().round(3).to_string()); print(o.survival.loc["broad"].unstack().round(3).to_string())
