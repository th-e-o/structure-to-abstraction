"""Test K of PROTOCOL_5.md. Usage: python graph_tests/events.py DIR   (DIR: train.jsonl and meta.json of huggingface.co/datasets/linxy/ICEWS14, zips/Pe.zip)"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

_k, sys.argv = sys.argv, sys.argv[:1]
from tolerant import *                                     # noqa: E402,F403
from condense import adjacency, walk                       # noqa: E402

sys.argv = _k


def load(d):
    q = [(json.loads(x)["query"], json.loads(x)["answer"]) for x in open(Path(d) / "x/train.jsonl")]; days = [int(t["name"][5:7]) for t in sorted(json.load(open(Path(d) / "meta.json"))["timestamp2idx"], key=lambda t: t["id"])]
    return [(h, o, days[t]) for (h, _, t), a in q for o in a if h != o]


def one_graph(j):
    n, s, r, A = j; A = rewire(A, r) if r else A; p, c, _ = condense(A); b1, b, lab = blocks(A, 12, 4)
    return dict(graph=n, sample=s, control=r, nodes=len(A), relations=int(A.sum() // 2), names=1 - c / p, bits=1 - b / b1, groups=lab.max() + 1)


if __name__ == "__main__":
    T = load(sys.argv[1]); print(len(T), "events"); G = []
    for n, m in (("events, year", range(1, 13)), ("events, January", (1,)), ("events, July", (7,))):
        E = sorted({(min(h, o), max(h, o)) for h, o, k in T if k in m}); print(n, len(E), "pairs,", len({v for e in E for v in e}), "actors")
        for s in range(5):
            w = walk(E, s); G.append((n, s, adjacency(w)[0]))
            if n == "events, year" and len(w) > 357:
                rng = np.random.default_rng([s, 51]); G.append(("events, year, thinned to 357", s, adjacency([w[i] for i in rng.permutation(len(w))[:357]])[0]))
    with ProcessPoolExecutor(4) as ex:
        d = pd.DataFrame(ex.map(one_graph, [(n, s, r, A) for n, s, A in G for r in range(11)]))
    o, c = d[d.control == 0].set_index(["graph", "sample"]), d[d.control > 0].groupby(["graph", "sample"])[["names", "bits"]].mean(); o["excess_names"], o["excess_bits"] = o.names - c.names, o.bits - c.bits
    t = o.groupby("graph").mean().drop(columns="control"); o.drop(columns="control").round(5).to_csv(OUT / "events.csv"); print(t.round(3).to_string()); print(o[["excess_names", "excess_bits"]].round(3).unstack().to_string())
