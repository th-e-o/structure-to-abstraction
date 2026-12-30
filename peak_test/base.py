"""Graphs of ICEWS 2018 (github.com/INK-USC/RE-Net, data/ICEWS18: train.txt, entity2id.txt; not copied here) and predicted curves."""
import sys
from pathlib import Path
_a, sys.argv = sys.argv, sys.argv[:1]
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "second_corpus"))
import run as Q                                            # noqa: E402
from run import *                                          # noqa: E402,F403
import pandas as pd                                        # noqa: E402
sys.argv = _a
HERE3 = Path(__file__).resolve().parent; OUT3 = HERE3 / "out"; WRITERS = ("deepseek", "qwen35", "mistral", "gemma")
Q.THEMES[:] = ["India", "Russia and Europe", "United States and East Asia", "Middle East"]


def graphs(d):
    name = {int(b): a.strip() for a, b in (l.rstrip("\n").split("\t")[:2] for l in open(Path(d) / "entity2id.txt", encoding="utf-8"))}; seen, cnt = collections.defaultdict(set), collections.Counter()
    for l in open(Path(d) / "train.txt"):
        h, _, o, t = (int(x) for x in l.split()[:4])
        if h != o: e = (min(h, o), max(h, o)); seen[e].add(t // 24 // 30); cnt[e] += 1
    E = sorted(e for e, v in seen.items() if len(v) >= 7); strong = [e for e in E if len(seen[e]) >= 8 and cnt[e] >= 100]; H = nx.Graph(E)
    com = sorted(nx.community.louvain_communities(H, seed=0), key=len, reverse=True)[:4]; order = [sorted(c, key=lambda v: (-H.degree(v), v)) for c in com]; cells = {}
    for s in S:
        for g in G:
            V = [(v, t) for t in range(s) for v in order[t][:g]]; ix = {v: i for i, (v, _) in enumerate(V)}
            cells[s, g] = dict(ids=[v for v, _ in V], labels=[name[v] for v, _ in V], theme=[t for _, t in V], edges=[(ix[a], ix[b]) for a, b in E if a in ix and b in ix])
    pos = {v: i for i, v in enumerate(H)}; return dict(cells=cells, pos=pos, refs=dict(broad=np.array([(pos[a], pos[b]) for a, b in E]), strong=np.array([(pos[a], pos[b]) for a, b in strong])))


def back(D, s, g):
    c = D["cells"][s, g]; b = np.full(len(D["pos"]), -1); b[[D["pos"][v] for v in c["ids"]]] = np.arange(len(c["ids"])); return b


def survival_curves():
    """logit(survival) = a + b ln(source relations), per writer, fitted on the two EARLIER corpora."""
    d = pd.read_csv(HERE3.parent / "second_corpus/out/scores.csv"); F = {}
    for w in WRITERS:
        x = d[(d.writer == w) & (d.corpus != "list")]; y = x.survival.clip(.01, .99); F[w] = np.polyfit(np.log(x.g1_edges), np.log(y / (1 - y)), 1)
    return lambda w, m: 1 / (1 + np.exp(-np.polyval(F[w], np.log(m))))


if __name__ == "__main__":
    D = graphs(sys.argv[1]); f = survival_curves(); rows = []
    for (s, g), c in D["cells"].items():
        assert len(set(c["labels"])) == len(c["labels"])
        for ref, e0 in D["refs"].items():
            cov = coverage(e0, back(D, s, g), edge_set(c["edges"]), len(c["ids"]))
            for w in WRITERS: rows.append(dict(ref=ref, writer=w, s=s, g=g, edges=len(c["edges"]), coverage=cov, survival=f(w, len(c["edges"])), recovery=cov * f(w, len(c["edges"]))))
    p = pd.DataFrame(rows); p.round(5).to_csv(OUT3 / "predictions.csv", index=False); print({r: len(e) for r, e in D["refs"].items()}, len(D["pos"]), "nodes"); print(p[(p.writer == "gemma")].pivot_table(index=["ref", "s"], columns="g", values=["edges", "coverage"]).round(3).to_string())
    print(p[p.ref == "broad"].pivot_table(index="writer", columns="g", values="survival").round(3).to_string()); m = p.groupby(["ref", "writer", "g"]).recovery.mean().unstack(); print(m.round(4).to_string()); print((m[64] / m[16] - 1).round(3).to_string()); print("predicted best size\n", m.idxmax(axis=1).to_string())
    for t in range(4): print(Q.THEMES[t], [l for l, x in zip(D["cells"][4, 16]["labels"], D["cells"][4, 16]["theme"]) if x == t][:9])
