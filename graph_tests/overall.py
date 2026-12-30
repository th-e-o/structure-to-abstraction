"""Test U of PROTOCOL_15.md. Usage: python graph_tests/overall.py show | run WRITER... | analyse"""
import sys

_u, sys.argv = sys.argv, sys.argv[:1]
from paper_invented import *                               # noqa: E402,F403

sys.argv = _u
KINDS = ("central", "groups", "between"); WRITERS4 = ("qwen35", "deepseek", "mistral", "gemma")
ASK = dict(central="For each node, give the probability (0 to 100) that it is among the 20 most linked nodes of the graph (247 nodes).",
           groups="A program split the graph into groups of nodes that are densely linked to one another. For each pair, give the probability (0 to 100) that the two nodes are in the same group.",
           between="A program split the graph into groups of nodes that are densely linked to one another. Each group is shown by its 5 most linked nodes. For each pair of groups, give the probability (0 to 100) that there are more links between these two groups than between most pairs of groups.")


def truth():
    f, L, V = O.features(64); G = nx.Graph(); G.add_nodes_from(sorted(V)); G.add_edges_from(sorted((min(map(int, e)), max(map(int, e))) for e in f[["i", "j"]].values)); C = sorted((sorted(c) for c in nx.community.louvain_communities(G, seed=0)), key=lambda c: (-len(c), c)); return G, C


def questions_all(G, C, r):
    d = dict(G.degree()); rng = np.random.default_rng([r, 121]); top = sorted(G, key=lambda v: (-d[v], v)); of = {v: i for i, c in enumerate(C) for v in c}
    rest = [v for v in top[20:] if d[v] >= 2 and d[v] < d[top[19]]]; Q = dict(central=[((v,), 1) for v in top[:20]] + [((int(v),), 0) for v in rng.choice(rest, 20, replace=False)])
    T, F, seen = [], [], set()
    for a in rng.permutation([v for v in G if d[v] >= 2]):
        a = int(a); far = [v for v in G if v != a and d[v] >= 2 and not G.has_edge(a, v)]; s = [v for v in far if of[v] == of[a]]; o = [v for v in far if of[v] != of[a]]
        if not s or len(T) == 20:
            continue
        b = int(s[rng.integers(len(s))]); g = min(abs(d[v] - d[b]) for v in o); o = [v for v in o if abs(d[v] - d[b]) == g]; c = int(o[rng.integers(len(o))])
        if frozenset((a, b)) in seen or frozenset((a, c)) in seen:
            continue
        seen |= {frozenset((a, b)), frozenset((a, c))}; T.append(((a, b), 1)); F.append(((a, c), 0))
    Q["groups"] = T + F; big = [c for c in C if len(c) >= 5]; P = [(i, j) for i in range(len(big)) for j in range(i)]; P = [P[i] for i in rng.permutation(len(P))[:40]]
    n = [sum(G.has_edge(a, b) for a in big[i] for b in big[j]) for i, j in P]; m = np.median(n); Q["between"] = [((i, j), int(x > m)) for (i, j), x in zip(P, n)]
    return {k: [v[i] for i in rng.permutation(len(v))] for k, v in Q.items()}, big, d


def ask_text(text, k, q, L, big, d):
    name = (lambda i: "[" + ", ".join(L[v] for v in sorted(big[i], key=lambda v: (-d[v], v))[:5]) + "]") if k == "between" else (lambda v: L[v])
    head = "A knowledge graph about things with invented names was described in the text below, which may leave many of its links out.\n\nTEXT:\n" + text if text else "A knowledge graph links things with invented names. No description of it is available."
    return head + "\n\n" + ASK[k] + " Use what is stated and what can be inferred from it. Use the whole range.\n\nCASES:\n" + "\n".join(f"{i+1}. " + " / ".join(name(v) for v in x) for i, (x, _) in enumerate(q)) + f'\n\nReturn JSON: {{"p": [{len(q)} numbers, in order]}}'


def one_read(who, r, t, text, L, G, C):
    Q, big, d = questions_all(G, C, r); R, api = client("qwen35"); out = []
    for k, q in Q.items():
        p = tries(R, api, "You answer questions about a graph you cannot see. Return strict JSON only.", ask_text(text, k, q, L, big, d), f"over_{who}_{r}_{t}_{k}", lambda x: len(x.get("p", [])) == len(q))["p"]
        out.append(dict(writer=who, rep=r, text=t, kind=k, words=len(text.split()), auc=auc([float(v) for v in p], [y for _, y in q])))
    return out


def run(ws):
    G, C = truth()
    for who in ws:
        rows, js = [], []; B = {x["rep"]: x["brief"] for x in json.load(open(OUT / f"paperinv_{who}_texts.json"))} if who != "-" else {}
        for r in range(10):
            f, L, V, E, _ = material(r)
            T = {"no text": ""} if who == "-" else {"synthesis": B[r], **{k: v[0] for k, v in lists(L, E, len(B[r].split()), [64, r, 1000, 3]).items()}}
            js += [(who, r, t, x, L, G, C) for t, x in T.items()]
        with ThreadPoolExecutor(5) as ex:
            for j, u in [(j, ex.submit(one_read, *j)) for j in js]:
                try:
                    rows += u.result()
                except Exception as e:                       # noqa: BLE001
                    print("failed", j[:3], type(e).__name__, str(e)[:120], flush=True)
        pd.DataFrame(rows).to_csv(OUT / f"overall_{'none' if who == '-' else who}.csv", index=False)


def analyse():
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("overall_*.csv")) if p.stem[8:] not in ("means", "tests")]); d = pd.concat([d, d.groupby(["writer", "rep", "text"], as_index=False).agg(words=("words", "mean"), auc=("auc", "mean"), n=("auc", "size")).query("n == 3").assign(kind="overall")])
    m = d.pivot_table(index=["writer", "text"], columns="kind", values="auc"); m.round(5).to_csv(OUT / "overall_means.csv"); print(m.round(3).to_string()); none = d[d.writer == "-"].pivot(index="rep", columns="kind", values="auc"); res = []
    for (w, k), x in d[d.writer != "-"].groupby(["writer", "kind"]):
        y = x.pivot(index="rep", columns="text", values="auc")
        for n, v in (("grouped list", y.synthesis - y["grouped list"]), ("random list", y.synthesis - y["random list"]), ("no text", y.synthesis - none[k] if k in none else y.synthesis * np.nan)):
            if v.notna().sum() > 1:
                res.append(dict(writer=w, kind=k, comparison="synthesis - " + n, diff=v.mean(), sd=v.std(), n=v.notna().sum(), p=flip(v)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "overall_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        G, C = truth(); print(len(G), G.number_of_edges(), "groups", [len(c) for c in C], "modularity %.2f" % nx.community.modularity(G, C)); Q, big, d = questions_all(G, C, 0); L = material(0)[1]
        for k, q in Q.items():
            print(k, len(q), sum(y for _, y in q), [d[x[0]] for x, y in q if y][:8], [d[x[0]] for x, y in q if not y][:8]); print(ask_text("X", k, q[:2], L, big, d)[110:], "\n")
        for t, (x, S) in lists(L, material(0)[3], 950, [64, 0, 1000, 3]).items():                 # what a perfect reader of each list would score
            H = nx.Graph(); H.add_nodes_from(G); H.add_edges_from(tuple(e) for e in S if len(e) == 2); of = lambda v: nx.single_source_shortest_path_length(H, v)
            print(t, "ceiling: central %.2f" % auc([H.degree(x[0]) for x, _ in Q["central"]], [y for _, y in Q["central"]]), "groups (closeness) %.2f" % auc([-of(a).get(b, 99) for (a, b), _ in Q["groups"]], [y for _, y in Q["groups"]]), "between %.2f" % auc([sum(H.has_edge(a, b) for a in big[i] for b in big[j]) for (i, j), _ in Q["between"]], [y for _, y in Q["between"]]))
    elif sys.argv[1] == "run":
        run(sys.argv[2:])
    else:
        analyse()
