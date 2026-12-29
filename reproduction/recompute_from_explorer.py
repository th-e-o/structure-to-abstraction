"""Recompute the TNL scores from the raw graphs packed in dashboard/graph_linkage_explorer.html
and compare them with the published tables. No API key needed.

The explorer stores G0, G1, every brief, both re-extractions of each brief (single pass and
chunked 3-pass) and nearest-label matches with the cosine rounded to 1/100. The published
threshold is cosine >= 0.45, so matches stored as exactly 45 may fall on either side of it:
small differences are expected.

Usage: python reproduction/recompute_from_explorer.py      writes reproduction/out/*.csv
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)
SPINE, FIG = ROOT / "experiments/out_spine", ROOT / "figdata"
TAU = 45
NPERM = 200


def load():
    t = (ROOT / "dashboard/graph_linkage_explorer.html").read_text(encoding="utf-8")
    start = t.index("const PACKED=") + len("const PACKED=")
    return json.JSONDecoder().raw_decode(t[start:])[0]


def edge_set(edges):
    return {(min(e[0], e[1]), max(e[0], e[1])) for e in edges if e[0] != e[1]}


def assign(match, tau):
    m = np.array(match)
    return np.where(m[:, 1] >= tau, m[:, 0], -1)


def coverage(ref_edges, block, cand, n):
    """Share of reference edges whose two ends land on distinct, linked candidate nodes."""
    adj = np.zeros((n + 1, n + 1), bool)          # last row/column = unassigned (-1)
    for a, b in cand:
        adj[a, b] = adj[b, a] = True
    return adj[block[ref_edges[:, 0]], block[ref_edges[:, 1]]].mean()


def chance(ref_edges, block, cand, n, rng):
    """Same score after permuting the assignment among assigned reference nodes."""
    idx = np.where(block >= 0)[0]
    vals = []
    for _ in range(NPERM):
        b = np.full_like(block, -1)
        b[rng.permutation(idx)] = block[idx]
        vals.append(coverage(ref_edges, b, cand, n))
    return float(np.mean(vals))


def transmission(g1_edges, back, cand):
    """G2 labels -> nearest G1 node; returns (k, recall, precision) against G1's edges."""
    pairs = edge_set([(back[a], back[b]) for a, b in cand if back[a] >= 0 and back[b] >= 0])
    hit = len(pairs & g1_edges)
    return len(pairs), hit / len(g1_edges), hit / len(pairs) if pairs else np.nan


def main():
    P = load()
    rng = np.random.default_rng(7)
    e0 = np.array(sorted(edge_set(P["data/g0.json"]["edges"])))
    g1_rows, rows = [], []
    for s in (1, 2, 3, 4):
        for g in (4, 8, 16, 32, 64):
            base = P[f"data/s{s}g{g}.json"]
            e1, n1 = edge_set(base["g1"]["edges"]), len(base["g1"]["labels"])
            b01 = assign(base["m_g0_g1"]["ab"], TAU)
            g1_rows.append(dict(Nscope=s, Ngran=g, nodes=n1, edges=len(e1),
                                cov=coverage(e0, b01, e1, n1)))
            for L in (130, 600, 1000, 2000):
                cell = base if L == 1000 else P.get(f"data/L{L}_s{s}g{g}.json")
                for rep in (cell["reps"] if cell else []):
                    for key, name in (("g2s", "single"), ("g2u", "chunked_all"),
                                      ("g2u", "chunked")):
                        G = rep[key]
                        # third field of a chunked edge = passes G0's admission rule
                        ed = [e for e in G["edges"] if name != "chunked" or e[2]]
                        e2, n2 = edge_set(ed), len(G["labels"])
                        # candidates are the nodes of the graph, as in the published scores
                        r = dict(Nscope=s, Ngran=g, N=s * g, length=L, rep=rep["rep"],
                                 extractor=name, words=len(rep["brief"].split()),
                                 g1_edges=len(e1), g2_edges=len(e2))
                        for tau in (45, 46):
                            r[f"cov{tau}"] = coverage(
                                e0, assign(rep[f"m_g0_{key}"]["ab"], tau), e2, n2)
                        if L == 1000:
                            r["chance"] = chance(e0, assign(rep[f"m_g0_{key}"]["ab"], TAU),
                                                 e2, n2, rng)
                        back = assign(rep[f"m_g1_{key}"]["ba"], TAU)
                        r["k"], r["rec"], r["prec"] = transmission(e1, back, e2)
                        rows.append(r)
    d1, d = pd.DataFrame(g1_rows), pd.DataFrame(rows)
    d1.round(5).to_csv(OUT / "g1_coverage.csv", index=False)
    d.round(5).to_csv(OUT / "g2_scores.csv", index=False)

    K = ["Nscope", "Ngran"]
    sel = lambda f: (lambda x: x[(x.arm == "TNL") & (x.C == "c3") & (x.topology == "modular")])(
        pd.read_csv(SPINE / f))
    rep = []

    def cmp(name, mine, theirs):
        j = pd.concat([mine.rename("mine"), theirs.rename("pub")], axis=1, join="inner").dropna()
        e = (j.mine - j["pub"]).abs()
        rep.append(dict(quantity=name, cells=len(j), mean_abs_diff=e.mean(), max_abs_diff=e.max(),
                        published_mean=j["pub"].mean(), corr=j.mine.corr(j["pub"])))

    one = d[(d.length == 1000) & (d.extractor == "single")].groupby(K).mean(numeric_only=True)
    pub2, pubt = sel("quotient_coverage_spine_g2.csv").set_index(K), sel("g2_vs_g1.csv").set_index(K)
    cmp("coverage G1->G0", d1.set_index(K)["cov"], sel("quotient_coverage_spine_g1.csv").set_index(K).cov_abs)
    cmp("recovery G2->G0", one.cov45, pub2.cov_abs)
    cmp("chance level G2->G0", one.chance, pub2.er_abs)
    cmp("G1 edges", one.g1_edges, pubt.ref_edges)
    cmp("relations k", one.k, pubt.k)
    cmp("recall G2->G1", one.rec, pubt.rec_glob)
    cmp("precision G2->G1", one.prec, pubt.prec_glob)
    ctl = pd.read_csv(FIG / "extractor_control_size.csv").set_index(K)
    chk = d[(d.length == 1000) & (d.extractor == "chunked")].groupby(K).mean(numeric_only=True)
    cmp("recovery, chunked", chk.cov45, ctl.m_cov)
    lk = K + ["length", "rep"]
    # the published 1000-word rows score a separate set of briefs that the explorer does not hold
    ln = pd.read_csv(FIG / "extractor_control_length.csv").query("length != 1000")
    for a, b in (("single", "baseline"), ("chunked", "matched_spine"), ("chunked_all", "matched_all")):
        m, t = d[d.extractor == a].set_index(lk), ln[ln.extractor == b].set_index(lk)
        cmp(f"lengths, recovery, {a}", m.cov45, t.cov_abs)
        cmp(f"lengths, relations, {a}", m.g2_edges, t.budget)
    rep = pd.DataFrame(rep)
    rep.round(5).to_csv(OUT / "comparison.csv", index=False)
    print(rep.round(4).to_string(index=False))
    c = one.reset_index().merge(pub2.cov_abs.reset_index(), on=K)
    print("\nargmax N per theme count (recomputed / published / minus chance)")
    for s, x in c.groupby("Nscope"):
        print(s, x.loc[x.cov45.idxmax(), "N"], x.loc[x.cov_abs.idxmax(), "N"],
              x.loc[(x.cov45 - x.chance).idxmax(), "N"])
    print("\nfour themes: scores by extractor, brief length and N")
    y = d[(d.Nscope == 4) & (d.extractor != "chunked_all")]
    for v in ("g2_edges", "k", "rec", "prec", "cov45"):
        print(v); print(y.pivot_table(index=["extractor", "length"], columns="N", values=v).round(3).to_string())


if __name__ == "__main__":
    main()
