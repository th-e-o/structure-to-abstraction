"""Study 2 of PROTOCOL.md: is the shape of the graph kept better than by a random loss? No API call. Usage: python graph_tests/shape.py"""
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import adjusted_rand_score

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "omissions")]
import omissions as O                                      # noqa: E402

OUT = HERE / "out"
M = ["hubs", "importance", "blocks", "groups"]
NDRAW = 200


def louvain(V, E, seed):
    G = nx.Graph(); G.add_nodes_from(V); G.add_edges_from(E)
    lab = {}
    for i, c in enumerate(nx.community.louvain_communities(G, seed=seed)):
        for v in c:
            lab[v] = i
    return np.array([lab[v] for v in V])


class Shape:
    def __init__(self, E):
        self.V = sorted({v for e in E for v in e}); ix = {v: i for i, v in enumerate(self.V)}
        self.E = np.array([(ix[a], ix[b]) for a, b in E]); n = self.n = len(self.V)
        self.deg = np.bincount(self.E.ravel(), minlength=n)
        self.lab = louvain(range(n), self.E.tolist(), 0); self.k = self.lab.max() + 1
        self.block = self.blocks(self.E)

    def blocks(self, E):
        p = np.sort(self.lab[E], axis=1)
        return np.bincount(p[:, 0] * self.k + p[:, 1], minlength=self.k ** 2)[np.triu(np.ones((self.k, self.k), bool)).ravel()]

    def top(self, d, m=10):
        """Expected membership of the top m, ties shared equally."""
        cut = np.sort(d)[-m]; w = (d > cut).astype(float); t = d == cut
        w[t] = (m - w.sum()) / t.sum()
        return w

    def measure(self, keep, seeds):
        E = self.E[keep]; d = np.bincount(E.ravel(), minlength=self.n)
        return [np.minimum(self.top(self.deg), self.top(d)).sum() / 10, spearmanr(self.deg, d)[0], np.corrcoef(self.block, self.blocks(E))[0, 1],
                np.mean([adjusted_rand_score(self.lab, louvain(range(self.n), E.tolist(), s)) for s in seeds])]


def main():
    rows = []
    for pre, model in (("order_", "terra"), ("order_luna_", "luna")):
        for g in (32, 64):
            f, L, _ = O.features(g); d, _ = O.order_data(pre, g, f, L)
            for variant in ("all", "no connectors"):
                x0 = d if variant == "all" else d[d.connector == 0]
                E = sorted(set(zip(x0.i, x0.j))); S = Shape(E); pos = {e: n for n, e in enumerate(E)}
                rng = np.random.default_rng(0)
                for b, x in x0.groupby("brief"):
                    o = np.array([pos[e] for e in zip(x.i, x.j)]); keep = np.zeros(len(E), bool); keep[o] = x.kept.values > 0
                    st = np.empty(len(E), object); st[o] = [f"{min(p)}{max(p)}{int(r * 3)}" for p, r in zip(zip(x.ta, x.tb), x["rank"])]
                    obs = S.measure(keep, range(5)); U, W = [], []
                    for _ in range(NDRAW):
                        U.append(S.measure(rng.choice(len(E), keep.sum(), replace=False), [0]))
                        k = np.zeros(len(E), bool)
                        for s in np.unique(st):
                            i = np.where(st == s)[0]; k[rng.choice(i, keep[i].sum(), replace=False)] = True
                        W.append(S.measure(k, [0]))
                    U, W = np.nanmean(U, 0), np.nanmean(W, 0)
                    rows += [dict(model=model, N=4 * g, variant=variant, brief=b, kept=keep.mean(), measure=m, observed=obs[j], uniform=U[j], stratified=W[j]) for j, m in enumerate(M)]
    d = pd.DataFrame(rows); d.round(5).to_csv(OUT / "shape_briefs.csv", index=False)
    rng = np.random.default_rng(1)

    def flip(v):
        return (1 + (np.abs((rng.choice([-1, 1], (20000, len(v))) * v).mean(1)) >= abs(v.mean()) - 1e-12).sum()) / 20001
    r = pd.DataFrame([dict(variant=v, N=N, model=m, measure=q, observed=x.observed.mean(), uniform=x.uniform.mean(), stratified=x.stratified.mean(),
                           diff=(x.observed - x.uniform).mean(), p=flip((x.observed - x.uniform).values),
                           diff_strat=(x.observed - x.stratified).mean(), p_strat=flip((x.observed - x.stratified).values))
                      for (v, N, m, q), x in d.groupby(["variant", "N", "model", "measure"], sort=False)])
    r.round(4).to_csv(OUT / "shape_summary.csv", index=False); print(r.round(3).to_string())


if __name__ == "__main__":
    main()
