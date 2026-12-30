"""Scores and tests of PROTOCOL.md. Usage: python names_control/analyse.py"""
from run import *
import pandas as pd

PEAK = {1: 32, 2: 8, 3: 8, 4: 8}                      # published peak, nodes per theme


def exact(L1, L2):
    ix = {t: i for i, t in enumerate(L2)}; return np.array([ix.get(l.lower().strip(), -1) for l in L1])


def pairs_said(b, e2):
    return edge_set([(b[x], b[y]) for x, y in e2 if b[x] >= 0 and b[y] >= 0])


def score(x):
    s, g, r = x["s"], x["g"], x["rep"]; c = cell(s, g); L1 = labels(s, g, r, x["arm"]); e1 = edge_set(c["g1"]["edges"]); L2, e2 = R.g2_of([dict(s=a, r=b, o=d) for a, b, d in x["triples"]])
    b01 = stored_assign(c["m_g0_g1"]["ab"], 45); f, b = match(L1, L2, .75), match(L2, L1, .75); fx = exact(L1, L2); k, rec, prec = transmission(e1, b, e2)
    out = dict(writer=x["writer"], arm=x["arm"], s=s, g=g, N=s * g, rep=r, words=len(x["brief"].split()), g2_edges=len(e2), through=coverage(E0, through(b01, f), e2, len(L2)), through_exact=coverage(E0, through(b01, fx), e2, len(L2)), rec=rec, prec=prec, leak=np.nan, leak_chance=np.nan)
    if x["arm"] == "shuffled" and g >= 16:            # real pairs of names that were not given but are asserted
        T = c["g1"]["labels"]; at = {l: i for i, l in enumerate(T)}; name = [at[l] for l in L1]; given = {tuple(sorted((name[a], name[b]))) for a, b in e1}
        said = {tuple(sorted((name[a], name[b]))) for a, b in pairs_said(b, e2)} - given; share = lambda E: len(said & (E - given)) / max(1, len(E - given)); rng = np.random.default_rng([s, g, r, 9]); null = []
        for _ in range(50):
            q = rng.permutation(len(T)); null.append(share({tuple(sorted((int(q[a]), int(q[b])))) for a, b in e1}))
        out |= dict(leak=share(e1), leak_chance=np.mean(null))
    return out


def flip(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    if len(v) < 5:
        return np.nan
    z = np.random.default_rng(0).choice([-1, 1], (50000, len(v))); return (1 + (abs(z @ v) >= abs(v.sum()) - 1e-12).sum()) / 50001


if __name__ == "__main__":
    X = [x for p in sorted(OUT.glob("briefs_*.json")) for x in json.loads(p.read_text(encoding="utf-8"))]; ok = [x for x in X if x["triples"]]; print(len(X), "briefs,", len(X) - len(ok), "missing")
    embed([t for x in ok for t in R.g2_of([dict(s=a, r=b, o=d) for a, b, d in x["triples"]])[0] + [l.lower().strip() for l in labels(x["s"], x["g"], x["rep"], x["arm"])]]); save_vectors()
    d = pd.DataFrame([score(x) for x in ok]); d.round(5).to_csv(OUT / "scores.csv", index=False); T = []
    for v in ("through", "through_exact", "rec", "words"):
        print("\n" + v); print(d.pivot_table(index=["writer", "arm", "s"], columns="g", values=v).round(4).to_string())
    for w, y in d.groupby("writer"):
        A = {}
        for arm, z in y.groupby("arm"):
            q = z.pivot(index=["s", "rep"], columns="g", values="through"); top = pd.Series({i: q.loc[i, PEAK[i[0]]] for i in q.index}); A[arm] = q
            m = z.groupby(["s", "N"]).through.mean().reset_index(); pk = "/".join(str(int(u.loc[u.through.idxmax(), "N"])) for _, u in m.groupby("s"))
            for n, dv in (("rise", top - q[4]), ("fall", top - q[64])):
                T.append(dict(writer=w, arm=arm, test=n, diff=dv.mean(), n=dv.notna().sum(), above=(dv > 0).sum(), p=flip(dv), peaks=pk))
        for arm in ("shuffled", "invented"):
            for g in G:
                dv = (A["true"] - A[arm])[g]; T.append(dict(writer=w, arm="true-" + arm, test=f"g{g}", diff=dv.mean(), n=dv.notna().sum(), above=(dv > 0).sum(), p=flip(dv)))
        z = y[y.leak.notna()]; dv = z.leak - z.leak_chance; T.append(dict(writer=w, arm="shuffled", test="leak", diff=dv.mean(), n=len(dv), above=(dv > 0).sum(), p=flip(dv)))
    t = pd.DataFrame(T); t.round(5).to_csv(OUT / "tests.csv", index=False); print("\n", t.round(4).to_string())
