"""Test Z of PROTOCOL_21.md. Usage: python graph_tests/sorting.py show KG ICEWS | run KG ICEWS fast|slow | analyse"""
import sys

_z, sys.argv = sys.argv, sys.argv[:1]
import other_reader as W                                   # noqa: E402
from more_graphs import *                                  # noqa: E402,F403
from more_graphs import flip2                              # noqa: E402
from dense_news import graphs_                             # noqa: E402

sys.argv = _z
OLD = {"news (paper)": ("news, 256 nodes", 0), **{f"freebase{i}": ("FB15k-237", i) for i in (0, 1, 4)}, **{f"wordnet{i}": ("WN18RR", i) for i in (0, 2)}, "umls1": ("UMLS, one relation", 1), "kinship1": ("Kinship, one relation", 1)}
ORDERS = ("random order", "list by hub", "full neighbour list", "grouped at random")


def ten(kg, ic):
    G = {(n, s): A for n, s, A in graphs(kg)}; D = {k: G[v] for k, v in OLD.items()}
    return {**D, **{f"events{s}": A for k, s, A, _ in graphs_(ic) if k == "year" and s < 2}}


def order(t, A, L, s):
    rng = np.random.default_rng([s, 141]); E = [tuple(map(int, e)) for e in rng.permutation(np.argwhere(np.triu(A)))]; E = [e if rng.random() < .5 else e[::-1] for e in E]
    if t == "random order":
        return "\n".join(f"{L[a]} is linked to {L[b]}." for a, b in E)
    if t == "list by hub":
        return "\n".join(hub(A, L))
    by = {}
    for a, b in E:
        by.setdefault(a, []).append(b)
        if t == "full neighbour list":
            by.setdefault(b, []).append(a)
    K = [int(v) for v in rng.permutation(list(by))]; return "\n".join(f"{L[v]} is linked to {', '.join(L[u] for u in by[v])}." for v in K)


def read1(who, A, g, s, t):
    L = names(len(A), s); x = order(t, A, L, s)
    if who == "fast":
        return W.other("deepseek", A, g, s, "sort", t, x)
    return dict(reader="qwen35", graph=g, writer="sort", rep=s, text=t, words=len(x.split()), **read_(f"sort_{g}_{s}_{t}", x, cases(A, s), L))


def analyse():
    res = []
    for who in ("fast", "slow"):
        if not (OUT / f"sorting_{who}.csv").exists():
            continue
        d = pd.read_csv(OUT / f"sorting_{who}.csv"); d["two"] = d[["alike", "between"]].mean(axis=1); d["overall"] = d[list(KIN)].mean(axis=1); print(who); print(d.pivot_table(index="graph", columns="text", values="two").round(2).to_string()); print(d.groupby("text")[["words", *KIN, "two", "overall"]].mean().round(3).to_string())
        for k in ("two", "overall", *KIN):
            w = d.pivot_table(index=["graph", "rep"], columns="text", values=k)
            for a, b in (("list by hub", "random order"), ("full neighbour list", "random order"), ("grouped at random", "random order"), ("full neighbour list", "list by hub")):
                v = (w[a] - w[b]).dropna().groupby("graph").mean(); res.append(dict(reader=who, comparison=f"{a} - {b}", kind=k, diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=flip2(v.values)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "sorting_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        for g, A in ten(*sys.argv[2:4]).items():
            Q = cases(A, 0); print(g, len(A), A.sum() // 2, {k: (len(v), sum(y for _, y in v)) for k, v in Q.items()}, "words", {t: len(order(t, A, names(len(A), 0), 0).split()) for t in ORDERS})
    elif sys.argv[1] == "run":
        D = ten(*sys.argv[2:4]); who = sys.argv[4]; J = [(who, D[g], g, s, t) for s in range(6 if who == "fast" else 2) for g in D for t in ORDERS]; rows = []
        with ThreadPoolExecutor(6) as ex:
            for j, f in [(j[2:], ex.submit(read1, *j)) for j in J]:
                try:
                    rows.append(f.result())
                except Exception as e:                       # noqa: BLE001
                    print("failed", j, type(e).__name__, str(e)[:100], flush=True)
        pd.DataFrame(rows).to_csv(OUT / f"sorting_{who}.csv", index=False); analyse()
    else:
        analyse()
