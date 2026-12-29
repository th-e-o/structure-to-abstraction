"""Repeats the random-sample control, the repetition check and the position check on the briefs of a
current model (reproduction/out_rerun, branch claude/project-thread-tp9btw).
G2 labels are matched to G1 labels by normalised string (case, hyphens, leading "the", plural, or the
longest G1 label contained in the G2 label), so no embedding is needed. The recall this gives is
printed next to the embedding-based recall of scores.csv as a check.
Usage: python exploration/explore4.py DIR     DIR holds scores.csv and graphs.json
"""
import sys
from explore2 import *

D = Path(sys.argv[1])


def key(t):
    w = norm(t).replace(".", " ").replace("$", " ").split()
    w = w[1:] if w[:1] == ["the"] else w
    return " ".join(x[:-1] if len(x) > 3 and x.endswith("s") and not x.endswith("ss") else x for x in w)


def finder(first):
    ks = sorted(first, key=len, reverse=True); memo = {}
    def f(t):
        q = key(t)
        if q not in memo:
            memo[q] = first.get(q, next((first[x] for x in ks if f" {x} " in f" {q} "), None))
        return memo[q]
    return f


def main():
    sc = pd.read_csv(D / "scores.csv"); gr = json.loads((D / "graphs.json").read_text(encoding="utf-8"))
    sc = sc[sc.ok.astype(str) == "True"]
    rows = []
    for _, r in sc.iterrows():
        c = cell(r.s, r.g); e1 = sorted(eset(c["g1"]["edges"])); n = len(c["g1"]["labels"])
        b = assign(c["m_g0_g1"]["ab"]); k = int(round(r.rec * len(e1)))
        full = hits(E0, b, e1, n).mean()
        sim = np.mean([hits(E0, b, [e1[i] for i in rng.permutation(len(e1))[:k]], n).mean() for _ in range(50)]) if k else 0
        rows.append(dict(cond=r.cond, themes=r.s, N=r.N, kept=k, coverage=full, observed=r["cov"], random=sim, chance=r.chance))
    d = pd.DataFrame(rows).groupby(["cond", "themes", "N"]).mean().reset_index(); d["ratio"] = d.observed / d.random
    save(d, "rerun_null_bump.csv")
    for c, x in d.groupby("cond"):
        print("\n", c, "corr", round(x.observed.corr(x.random), 3))
        for s, y in x.groupby("themes"):
            print(s, "peak observed", y.loc[y.observed.idxmax(), "N"], "random", y.loc[y.random.idxmax(), "N"])
        print(x[x.themes == 4].round(3).to_string())
    K = {}
    ex = []
    for g in gr:
        G = cell(g["s"], g["g"])["g1"]; first = {}
        can = [first.setdefault(key(l), i) for i, l in enumerate(G["labels"])]
        e1 = eset([(can[a], can[b]) for a, b in G["edges"]])
        f = finder(first)
        P2 = [(f(str(t.get("s", ""))), f(str(t.get("o", ""))))
              for t in g["triples"] if isinstance(t, dict)]
        ex.append(np.mean([a is not None and b is not None for a, b in P2]) if P2 else np.nan)
        K.setdefault((g["cond"], g["s"], g["g"]), []).append((eset([p for p in P2 if None not in p]) & e1, e1, G["theme"], g["g"], G["labels"], g["brief"]))
    print("\ntriples with both ends matched by string", np.nanmean(ex).round(3))
    rec = sc.groupby(["cond", "s", "g"]).rec.mean(); ck = []
    for q, L in K.items():
        if q[0] == "paper": ck.append((np.mean([len(x[0]) / len(x[1]) for x in L]), rec[q]))
    ck = np.array(ck); print("recall by string / by embedding, paper prompt:", ck.mean(0).round(3), "corr", np.corrcoef(ck.T)[0, 1].round(3))
    un, po = [], []
    for (c, s, g), L in K.items():
        if c != "paper": continue
        e1, th = L[0][1], L[0][2]; ks = [x[0] for x in L]; m = len(e1)
        if len(ks) == 3:
            inter = np.mean([len(ks[a] & ks[b]) for a, b in ((0, 1), (0, 2), (1, 2))])
            exp = np.mean([len(ks[a]) * len(ks[b]) / m for a, b in ((0, 1), (0, 2), (1, 2))])
            un.append(dict(themes=s, N=s * g, m=m, one=np.mean([len(k) for k in ks]) / m, union3=len(set().union(*ks)) / m,
                           indep=1 - np.prod([1 - len(k) / m for k in ks]), overlap=inter / exp if exp else np.nan))
        if s == 4:
            for t in range(4):
                w = [e for e in e1 if th[e[0]] == th[e[1]] == t]
                po.append(dict(N=s * g, theme=t + 1, kept=np.mean([e in k for k in ks for e in w])))
    un = pd.DataFrame(un).sort_values(["themes", "N"]); save(un, "rerun_repetition_union.csv"); print(un.round(3).to_string())
    po = pd.DataFrame(po).pivot(index="N", columns="theme", values="kept"); save(po, "rerun_position_theme.csv", True); print(po.round(3))


if __name__ == "__main__":
    main()
