"""Test AC of PROTOCOL_24.md. Usage: python graph_tests/growing.py show KG ICEWS | run KG ICEWS | analyse"""
import sys

_g, sys.argv = sys.argv, sys.argv[:1]
from layout_summary import *                               # noqa: E402,F403
from layout_summary import W, flip2                        # noqa: E402
from dense_news import load as events                      # noqa: E402
from pathlib import Path                                   # noqa: E402

sys.argv = _g
SIZES, REPS, WORDS = (200, 400, 800, 1600, 3200), 2, 600
TEXTS = ("random order", "neighbours", "summary", "neighbours, cut")


def grow(E, seed):
    G = nx.Graph([(a, b) for a, b in E if a != b]); G = G.subgraph(max(nx.connected_components(G), key=len)); N = {v: sorted(G[v]) for v in G}
    rng = np.random.default_rng([seed, 151]); V = sorted(G); start = v = V[rng.integers(len(V))]; S, order_, m, out = {v}, [v], [0], {}
    while m[-1] < SIZES[-1]:
        v = start if rng.random() < .1 else N[v][rng.integers(len(N[v]))]
        if v not in S:
            m.append(m[-1] + sum(u in S for u in N[v])); S.add(v); order_.append(v)
    for z in SIZES:
        k = int(np.argmin([abs(x - z) for x in m])) + 1; out[z] = nx.to_numpy_array(G.subgraph(order_[:k]), nodelist=order_[:k], dtype=int, weight=None)
    return out


def growing(kg, ic):
    E = {}
    for n, f in (("freebase", "FB15k-237"), ("wordnet", "WN18RR")):
        t = pd.read_csv(Path(kg) / f / "train.csv", dtype=str, keep_default_na=False); E[n] = sorted(set(zip(t["head"], t["tail"])))
    E["events"] = sorted({(min(h, o), max(h, o)) for h, o, _ in events(ic)})
    return {f"{n}{i}": grow(E[n], i) for n, k in (("freebase", 4), ("events", 4), ("wordnet", 2)) for i in range(k)}


def summary(A, g, z, s):
    L = names(len(A), s); R, _ = client("gemma"); V = np.random.default_rng([s, 143]).permutation(len(A)); lo = WORDS - 20
    p = f"This knowledge graph links {len(A)} objects. NODES are the objects; EDGES are the links (they have no direction). Using ONLY this graph, {R.TASK['paper']}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n{order('full neighbour list', A, L, s)}\n\nReturn JSON: {{\"brief\": \"<{lo}-{WORDS} word brief>\"}}"
    b = tries(R, FreeApi("qwen35"), R.BRIEF_SYS["paper"].replace("950-1050", f"{lo}-{WORDS}"), p, f"grow_{g}_{z}_{s}", lambda y: len(str(y.get("brief", "")).split()) >= .4 * WORDS)["brief"]
    return " ".join(b.split()[:WORDS])


def written(A, g, z, s):
    b = summary(A, g, z, s); x = " ".join(order("full neighbour list", A, names(len(A), s), s).split()[:len(b.split())])
    return [row(A, g, z, s, "summary", b), row(A, g, z, s, "neighbours, cut", x)], dict(graph=g, links=z, rep=s, brief=b)


def row(A, g, z, s, t, x):
    return dict(W.other("deepseek", A, f"{g}_{z}", s, "grow", t, x), graph=g, size=z, nodes=len(A), links=int(A.sum() // 2))


def whole(A, g, z, s):
    L = names(len(A), s); return [row(A, g, z, s, t, order(o, A, L, s)) for t, o in (("random order", "random order"), ("neighbours", "full neighbour list"))], None


def analyse():
    d = pd.read_csv(OUT / "growing.csv"); d["overall"] = d[list(KIN)].mean(axis=1); c = ["overall", *KIN]
    print(d.groupby(["size", "text"])[["nodes", "links", "words", *c]].mean().round(3).to_string()); print(d.groupby(["size", "text"]).size().unstack().to_string()); res = []
    for k in c:
        w = d.pivot_table(index=["graph", "size"], columns="text", values=k); D = {}
        for a, b in (("summary", "neighbours"), ("neighbours", "random order"), ("summary", "random order"), ("summary", "neighbours, cut")):
            D[a, b] = (w[a] - w[b]).unstack("size")
            for n, v in [(str(z), D[a, b][z]) for z in SIZES] + [("3200 minus 200", D[a, b][3200] - D[a, b][200])]:
                v = v.dropna(); res.append(dict(kind=k, comparison=f"{a} - {b}", size=n, diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=flip2(v.values)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "growing_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        for g, D in growing(*sys.argv[2:4]).items():
            for z, A in D.items():
                L = names(len(A), 0); Q = cases(A, 0); print(g, z, len(A), A.sum() // 2, {k: (len(v), sum(y for _, y in v)) for k, v in Q.items()}, "words", len(order("random order", A, L, 0).split()), len(order("full neighbour list", A, L, 0).split()), flush=True)
    elif sys.argv[1] == "run":
        D = growing(*sys.argv[2:4]); rows, B = [], []; J = [(f, D[g][z], g, z, s) for f in (whole, written) for s in range(REPS) for g in D for z in SIZES]
        with ThreadPoolExecutor(6) as ex:
            for j, f in [((j[0].__name__, *j[2:]), ex.submit(*j)) for j in J]:
                try:
                    a, b = f.result(); rows += a; B += [b] if b else []
                except Exception as e:                       # noqa: BLE001
                    print("failed", j, type(e).__name__, str(e)[:120], flush=True)
        pd.DataFrame(rows).to_csv(OUT / "growing.csv", index=False); (OUT / "growing_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); analyse()
    else:
        analyse()
