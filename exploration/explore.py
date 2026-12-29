"""Exploratory stress tests of the TNL result. No API key needed (about 1 minute).
Uses the raw graphs in dashboard/graph_linkage_explorer.html and the published CSV tables.
Usage: python exploration/explore.py     writes exploration/out/*.csv
"""
import json
from pathlib import Path
import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)
TAU = 45
rng = np.random.default_rng(0)
pd.set_option("display.width", 200)


def load():
    t = (ROOT / "dashboard/graph_linkage_explorer.html").read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(t[t.index("const PACKED=") + 13:])[0]


def eset(edges):
    return {(min(e[0], e[1]), max(e[0], e[1])) for e in edges if e[0] != e[1]}


def assign(m, tau=TAU):
    m = np.array(m)
    return np.where(m[:, 1] >= tau, m[:, 0], -1)


def hits(ref, block, cand, n):
    adj = np.zeros((n + 1, n + 1), bool)
    for a, b in cand:
        adj[a, b] = adj[b, a] = True
    return adj[block[ref[:, 0]], block[ref[:, 1]]]


def chance(ref, block, cand, n, nperm=50):
    idx = np.where(block >= 0)[0]
    v = []
    for _ in range(nperm):
        b = np.full_like(block, -1)
        b[rng.permutation(idx)] = block[idx]
        v.append(hits(ref, b, cand, n).mean())
    return np.mean(v)


def pairs(rep, key="g2s"):
    back = assign(rep[f"m_g1_{key}"]["ba"])
    return eset([(back[a], back[b]) for a, b, *_ in rep[key]["edges"]
                 if back[a] >= 0 and back[b] >= 0])


P = load()
E0 = np.array(sorted(eset(P["data/g0.json"]["edges"])))
CELLS = [(s, g) for s in (1, 2, 3, 4) for g in (4, 8, 16, 32, 64)]
cell = lambda s, g: P[f"data/s{s}g{g}.json"]


def save(df, name, idx=False):
    df.round(4).to_csv(OUT / name, index=idx)


def threshold():
    rows, H = [], {}
    for s, g in CELLS:
        for r in cell(s, g)["reps"]:
            e, n = eset(r["g2s"]["edges"]), len(r["g2s"]["labels"])
            for tau in (35, 40, 45, 50, 55, 60, 70, 80):
                b = assign(r["m_g0_g2s"]["ab"], tau)
                h = hits(E0, b, e, n)
                if tau == TAU:
                    H[s, g, r["rep"]] = h
                rows.append(dict(themes=s, N=s * g, tau=tau, rec=h.mean(),
                                 chance=chance(E0, b, e, n, 20)))
    d = pd.DataFrame(rows).groupby(["tau", "themes", "N"]).mean().reset_index()
    d["net"] = d.rec - d.chance
    save(d, "threshold.csv")
    pk = [dict(tau=t, themes=s, peak_raw=x.loc[x.rec.idxmax(), "N"], peak_net=x.loc[x.net.idxmax(), "N"],
               max_rec=x.rec.max(), rec_largest=x.rec.iloc[-1])
          for (t, s), x in d.groupby(["tau", "themes"])]
    pk = pd.DataFrame(pk)
    save(pk, "threshold_peaks.csv")
    print("\n1. PEAK SIZE BY THRESHOLD (raw)\n", pk.pivot(index="tau", columns="themes", values="peak_raw"))
    print("net of chance\n", pk.pivot(index="tau", columns="themes", values="peak_net"))
    print("max recovery\n", pk.pivot(index="tau", columns="themes", values="max_rec").round(3))
    # bootstrap: resample G0 edges and the three repetitions
    rows = []
    for s in (1, 2, 3, 4):
        gs = (4, 8, 16, 32, 64)
        A = np.array([[H[s, g, r["rep"]] for r in cell(s, g)["reps"]] for g in gs], float)
        cnt, drop = np.zeros(5), []
        for _ in range(2000):
            ed = rng.integers(0, len(E0), len(E0))
            m = np.array([A[i][rng.integers(0, 3, 3)].mean(0)[ed].mean() for i in range(5)])
            cnt[m.argmax()] += 1
            drop.append(m[1:4].max() - m[4])
        rows.append(dict(themes=s, **{f"N{s*g}": c / 2000 for g, c in zip(gs, cnt)},
                         peak=A.mean((1, 2)).max(), last=A.mean((1, 2))[-1],
                         drop_lo=np.percentile(drop, 2.5), drop_hi=np.percentile(drop, 97.5)))
    print("\n2. BOOTSTRAP OF THE PEAK")
    for r in rows:
        print({k: round(float(v), 3) for k, v in r.items()})
    pd.DataFrame(rows).round(4).to_csv(OUT / "bootstrap_peak.csv", index=False)


def null_bump():
    """Brief = random sample of G1 edges of the observed size. Does the bump appear anyway?"""
    rows = []
    for s, g in CELLS:
        c = cell(s, g)
        e1 = sorted(eset(c["g1"]["edges"])); n = len(c["g1"]["labels"]); S1 = set(e1)
        b = assign(c["m_g0_g1"]["ab"])
        full = hits(E0, b, e1, n).mean()
        for r in c["reps"]:
            kept = pairs(r) & S1
            sim = [hits(E0, b, [e1[i] for i in rng.permutation(len(e1))[:len(kept)]], n).mean()
                   for _ in range(100)]
            h = hits(E0, assign(r["m_g0_g2s"]["ab"]), eset(r["g2s"]["edges"]), len(r["g2s"]["labels"])).mean()
            rows.append(dict(themes=s, N=s * g, g1_edges=len(e1), kept=len(kept), coverage=full, observed=h,
                             kept_true=hits(E0, b, kept, n).mean(), kept_random=np.mean(sim),
                             product=full * len(kept) / len(e1)))
    d = pd.DataFrame(rows).groupby(["themes", "N"]).mean().reset_index()
    save(d, "null_bump.csv")
    print("\n3. RANDOM-SAMPLE NULL\n", d.round(3).to_string())
    print("corr observed/null", d.observed.corr(d.kept_random))
    for s, x in d.groupby("themes"):
        print(s, "peaks", {k: int(x.loc[x[k].idxmax(), "N"]) for k in ("observed", "kept_true", "kept_random")})


def selection():
    rows, un, en = [], [], []
    for s, g in CELLS:
        c = cell(s, g); th = c["g1"]["theme"]
        e1 = sorted(eset(c["g1"]["edges"])); S1 = set(e1); G = nx.Graph(e1)
        eb = nx.edge_betweenness_centrality(G)
        eb = {tuple(sorted(k)): v for k, v in eb.items()}
        K = [pairs(r) & S1 for r in c["reps"]]
        for i, e in enumerate(e1):
            rows.append(dict(themes=s, N=s * g, deg=G.degree(e[0]) + G.degree(e[1]), btw=eb[e],
                             order=i / len(e1), cross=th[e[0]] != th[e[1]], kept=np.mean([e in k for k in K])))
        m = len(e1); k = [len(x) for x in K]
        inter = np.mean([len(K[a] & K[b]) for a, b in ((0, 1), (0, 2), (1, 2))])
        exp = np.mean([k[a] * k[b] / m for a, b in ((0, 1), (0, 2), (1, 2))])
        un.append(dict(themes=s, N=s * g, m=m, one=np.mean(k) / m, union3=len(K[0] | K[1] | K[2]) / m,
                       union3_indep=1 - np.prod([1 - x / m for x in k]), overlap_vs_chance=inter / exp if exp else np.nan))
        # new relations: distance in G1 between their ends, against degree-matched random non-edges
        D = dict(nx.all_pairs_shortest_path_length(G))
        for r in c["reps"]:
            new = pairs(r) - S1
            if not new: continue
            ends = [x for e in new for x in e]
            null = []
            while len(null) < 300:
                a, b = rng.choice(ends, 2)
                if a != b and (min(a, b), max(a, b)) not in S1: null.append((a, b))
                elif len(set(ends)) < 4: break
            f = lambda L: np.mean([D.get(a, {}).get(b, 99) == 2 for a, b in L]) if L else np.nan
            en.append(dict(themes=s, N=s * g, new=len(new), d2=f(list(new)), d2_null=f(null)))
    d = pd.DataFrame(rows); big = d[d.N >= 64]
    print("\n4. WHICH EDGES SURVIVE (N>=64)")
    R = []
    for (s, N), x in big.groupby(["themes", "N"]):
        q = lambda c: stats.spearmanr(x[c], x.kept)[0]
        R.append(dict(themes=s, N=N, rho_degree=q("deg"), rho_betweenness=q("btw"), rho_order=q("order"),
                      kept_within=x[~x.cross].kept.mean(), kept_cross=x[x.cross].kept.mean(), n_cross=x.cross.sum()))
    R = pd.DataFrame(R); save(R, "edge_selection.csv"); print(R.round(3).to_string())
    un = pd.DataFrame(un); save(un, "repetition_union.csv")
    print("\n5. REPETITIONS\n", un.round(3).to_string())
    en = pd.DataFrame(en).groupby(["themes", "N"]).mean().reset_index(); save(en, "new_relations_distance.csv")
    print("\n6. NEW RELATIONS AT DISTANCE 2\n", en.round(3).to_string())


def published():
    print("\n7. ALL ARMS, PUBLISHED SCORE AGAINST PUBLISHED CHANCE LEVEL")
    out = []
    for f, arms in (("spine", ["TNL"]), ("nl512", ["NL", "HQ"])):
        for stage in ("g1", "g2"):
            d = pd.read_csv(ROOT / f"experiments/out_spine/quotient_coverage_{f}_{stage}.csv")
            d = d[(d.C == "c3") & (d.topology == "modular") & d.arm.isin(arms)]
            d["stage"] = stage; out.append(d)
    d = pd.concat(out); d["N"] = d.Nscope * d.Ngran
    save(d[["arm", "stage", "Nscope", "N", "cov_abs", "er_abs", "net"]], "chance_all_arms.csv")
    print(d.groupby(["arm", "stage"]).agg(cov=("cov_abs", "mean"), chance=("er_abs", "mean"),
          above=("net", lambda x: (x > 0).sum()), cells=("net", "size")).round(4))
    x = d[d.stage == "g2"]
    for (a, s), y in x.groupby(["arm", "Nscope"]):
        print(a, s, "raw peak", y.loc[y.cov_abs.idxmax(), "N"], "net peak", y.loc[y.net.idxmax(), "N"], "max net", y.net.max())
    j = pd.read_csv(ROOT / "experiments/out_spine/judge_labels.csv")
    t = pd.crosstab(j.regime, j.llm_label); print("\n8. JUDGE\n", t, "\nchi2 p", stats.chi2_contingency(t)[1])
    a = (j.llm_label == "abstractive")
    print(pd.crosstab([j.arm, j.regime], a)); print("source briefs", j.groupby(["arm", "s", "g", "rep"]).ngroups)


if __name__ == "__main__":
    published(); threshold(); null_bump(); selection()
