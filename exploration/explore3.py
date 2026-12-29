"""Third batch: duplicate labels, words per edge, clustered test of the judge table.
Usage: python exploration/explore3.py     writes exploration/out/*.csv
"""
from explore2 import *


def duplicates():
    rows = []
    for s, g in CELLS:
        c = cell(s, g); lab = [l.lower().strip() for l in c["g1"]["labels"]]
        first = {}; canon = np.array([first.setdefault(l, i) for i, l in enumerate(lab)])
        e1 = eset(c["g1"]["edges"]); m1 = eset([(canon[a], canon[b]) for a, b in e1])
        nm = [comention(lab, r["brief"])[1] for r in c["reps"]]
        for r, co in zip(c["reps"], nm):
            pm = lambda key: eset([(canon[a], canon[b]) for a, b in pairs(r, key)])
            rows.append(dict(themes=s, N=s * g, m=len(e1), unique_labels=len(first), m_merged=len(m1),
                self_recovery=len(e1 & m1) / len(e1), kept=len(pairs(r) & e1), kept_merged=len(pm("g2s") & m1),
                chunked_merged=len(pm("g2u") & m1), recall=len(pairs(r) & e1) / len(e1),
                recall_merged=len(pm("g2s") & m1) / len(m1), comention_merged=sum(co[a, b] for a, b in m1)))
    d = pd.DataFrame(rows).groupby(["themes", "N"]).mean().reset_index()
    save(d, "duplicate_labels.csv"); print("\n12. DUPLICATE G1 LABELS\n", d.round(3).to_string())


def words_per_edge():
    d = pd.read_csv(OUT / "extractor_free.csv"); d = d[(d.N >= 16)].copy()
    d["wpe"] = d.words / d.m
    for y in ("single", "chunked", "n_comention"):
        sh = (d[y] / d.m).clip(.01, .99); z = np.log(sh / (1 - sh))
        def r2(*X):
            X = np.column_stack([np.ones(len(d))] + [np.log(x) for x in X]); b = np.linalg.lstsq(X, z, rcond=None)[0]
            return 1 - ((z - X @ b) ** 2).sum() / ((z - z.mean()) ** 2).sum(), b
        print(y, "n", len(d), "R2 words/edge", round(r2(d.wpe)[0], 3), "| edges only", round(r2(d.m)[0], 3),
              "| edges+words", round(r2(d.m, d.words)[0], 3), "coefs", r2(d.m, d.words)[1].round(2))


def judge():
    j = pd.read_csv(ROOT / "experiments/out_spine/judge_labels.csv")
    j["a"] = (j.llm_label == "abstractive").astype(int); j["cl"] = j.groupby(["arm", "s", "g", "rep"]).ngroup()
    c = j.groupby("cl").agg(a=("a", "sum"), n=("a", "size"), reg=("regime", "first"), arm=("arm", "first"))
    diff = lambda r: c.a[r == "small"].sum() / c.n[r == "small"].sum() - c.a[r == "large"].sum() / c.n[r == "large"].sum()
    obs = diff(c.reg.values); v = []
    for _ in range(5000):
        r = c.reg.values.copy()
        for a in c.arm.unique():
            i = np.where(c.arm.values == a)[0]; r[i] = r[rng.permutation(i)]
        v.append(diff(r))
    print("\n13. ABSTRACTIVE SHARE small-large", round(obs, 3), "p (briefs permuted within arm)", np.mean(np.abs(v) >= abs(obs)))
    print(j.groupby(["arm", "regime"]).a.agg(["mean", "size"]).round(2))


def sample(g=64):
    r0 = np.random.default_rng(1); c = cell(4, g); lab = c["g1"]["labels"]; pool = []
    for r in c["reps"]:
        nm, co = comention(lab, r["brief"]); k = pairs(r)
        pool += [(r, a, b) for a, b in eset(c["g1"]["edges"]) if co[a, b] and (a, b) not in k]
    print("\n14. SAMPLE of co-named source edges the single pass missed; N", 4 * g, "pool", len(pool))
    for i in r0.permutation(len(pool))[:20]:
        r, a, b = pool[i]
        for x in re.split(r"(?<=[.;:!?])\s+", r["brief"]):
            if comention([lab[a], lab[b]], x)[0].all(): print(f"* [{lab[a]} | {lab[b]}]", x[:520]); break


def arrows():
    rows = []
    for (s, g) in CELLS:
        for r in cell(s, g)["reps"]:
            rows.append(dict(themes=s, N=s * g, arrows=len(re.findall(r"-+>|→", r["brief"]))))
    d = pd.DataFrame(rows).groupby(["themes", "N"]).arrows.agg(["mean", "max"]).reset_index()
    save(d, "arrows_in_briefs.csv"); print("\n15. LITERAL ARROWS IN BRIEFS\n", d.round(1).to_string())


if __name__ == "__main__":
    duplicates(); words_per_edge(); judge(); arrows(); sample(64); sample(16)
