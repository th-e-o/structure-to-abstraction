"""Tests AF and AG of PROTOCOL_26.md: summarize a graph in pieces; let a program point out the links left out.
Usage: python graph_tests/chunks.py show|trial|run WRITER KG ICEWS | analyse"""
import re
import sys

_c, sys.argv = sys.argv, sys.argv[:1]
from growing import *                                      # noqa: E402,F403
from layout_summary import said                            # noqa: E402
from rules import cut, hub                                      # noqa: E402
import api as API                                          # noqa: E402

sys.argv = _c
API.GATE = __import__("threading").Semaphore(1)                # shared service: one call at once per process
N, SIZE, PIECES, REP = 600, 800, 4, 2
ARMS = ("direct", "side by side", "assembled", "random pieces", "blind revision", "repaired", "repaired twice")
PAPER = "summarize the OVERALL situation in depth: main actors/factors, how they drive each other, and how the themes connect."


def writer(who):
    api = FreeApi(who); api.extra = dict(reasoning_effort="none"); return api        # with low effort qwen4-35b takes minutes per text here


def split(E, n, s, random=False):
    """Every link goes to exactly one piece, pieces of equal size. By groups: links sorted by the group of their most linked end, then cut."""
    if random:
        o = [E[i] for i in np.random.default_rng([s, 161]).permutation(len(E))]
    else:
        G = nx.Graph(E); C = sorted((sorted(c) for c in nx.community.louvain_communities(G, seed=0)), key=lambda c: (-len(c), c)); d = dict(G.degree())
        H = nx.Graph(); H.add_nodes_from(range(len(C))); of = {v: i for i, c in enumerate(C) for v in c}
        top = lambda e: max(e, key=lambda v: (d[v], -v))
        for a, b in E:
            if of[a] != of[b]:
                i, j = of[a], of[b]; H.add_edge(i, j, weight=H.get_edge_data(i, j, {"weight": 0})["weight"] + 1)
        path, left = [0], set(range(1, len(C)))                        # neighbouring groups follow each other
        while left:
            k = max(left, key=lambda i: (H.get_edge_data(path[-1], i, {"weight": 0})["weight"] / len(C[i]), -i)); path.append(k); left.remove(k)
        pos = {k: i for i, k in enumerate(path)}; o = sorted(E, key=lambda e: (pos[of[top(e)]], -d[top(e)], top(e), e))
    return [[tuple(map(int, e)) for e in x] for x in np.array_split(np.array(o), n)]


def graph_text(E, L, s):
    rng = np.random.default_rng([s, 163, len(E)]); V = [int(v) for v in rng.permutation(sorted({v for e in E for v in e}))]; E = [E[i] for i in rng.permutation(len(E))]
    return V, f"NODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n" + "\n".join(f"{L[a]} -- {L[b]}" for a, b in E)


def write(who, p, words, tag):
    R, _ = client("gemma"); lo = words - max(10, words // 30); fmt = f'\n\nReturn JSON: {{"brief": "<{lo}-{words} word brief>"}}'
    b = tries(R, writer(who), R.BRIEF_SYS["paper"].replace("950-1050", f"{lo}-{words}"), p + fmt, tag, lambda y: len(str(y.get("brief", "")).split()) >= .4 * words)["brief"]
    return " ".join(str(b).split())


def cut_(b, n):
    return " ".join(b.split()[:n])


def summary_(who, E, L, s, words, tag):
    V, g = graph_text(E, L, s); return write(who, f"This knowledge graph links {len(V)} objects. NODES are the objects; EDGES are the links (they have no direction). Using ONLY this graph, {PAPER}\n\n{g}", words, tag)


def stated_pairs(b, L):
    ix = {n: i for i, n in enumerate(L)}; P = set()
    for x in re.split(r"(?<=[.!?;])\s+|\n", b.lower()):
        v = sorted({ix[t] for t in re.findall(r"[a-z]+", x) if t in ix}); P |= {(a, c) for i, a in enumerate(v) for c in v[i + 1:]}
    return P


def revise(who, b, E, L, s, tag, told):
    V, g = graph_text(E, L, s); P = stated_pairs(b, L); miss = [e for e in E if (min(e), max(e)) not in P]; by = nx.Graph(miss); left = set(map(frozenset, miss)); X = []
    while left:                                                       # missing links grouped by the node that has most of them
        v = max(by, key=lambda v: (by.degree(v), -v)); t = sorted(by[v]); X.append(f"{L[v]} -- {', '.join(L[u] for u in t)}"); left -= {frozenset((v, u)) for u in t}; by.remove_node(v)
    p = (f"This knowledge graph links {len(V)} objects. NODES are the objects; EDGES are the links (they have no direction).\n\n{g}\n\nCURRENT BRIEF:\n{b}\n\n"
         + (f"A program compared the brief with the graph: the {len(miss)} links below are not stated in it.\n\nLINKS LEFT OUT, grouped by object:\n" + "\n".join(X) + "\n\n" if told else "")
         + f"Rewrite the brief so that it conveys as many links of the graph as possible{' , especially those left out,'.replace(' ,', ',') if told else ''} in the same length. State links together when they share objects, and shorten what says nothing about the links. It must stay a readable brief about the overall situation. Never state a link that is not in the graph.")
    return write(who, p, N, tag), len(miss)


def extracted(b, A, L, tag):
    """Relations asserted by the text, extracted by a model from passages of about 120 words, names matched exactly."""
    R, _ = client("gemma"); api = writer("deepseek"); ix = {n: i for i, n in enumerate(L)}; S = re.split(r"(?<=[.!?;])\s+", b); C, c = [], []
    for x in S:
        c.append(x)
        if len(" ".join(c).split()) >= 120:
            C.append(" ".join(c)); c = []
    C += [" ".join(c)] if c else []; P = set()
    for i, x in enumerate(C):
        p = (R.extract_prompt(x).split("\n\nReturn JSON")[0] + '\n\nOne pair per link: if an object is linked to five others, give five pairs. Do not pair objects that are only named together.\n\nReturn JSON: {"pairs": [["object", "object"], ...]}')
        for t in tries(R, api, R.EXTRACT_SYS, p, f"chx_{tag}_{i}", lambda y: isinstance(y.get("pairs"), list))["pairs"]:
            if isinstance(t, list) and len(t) == 2:
                v = [ix.get(re.sub(r"[^a-z]", "", str(z).lower())) for z in t]
                if None not in v and v[0] != v[1]:
                    P.add((min(v), max(v)))
    return P


def listing(E, L, words, s):
    return lists(L, E, words, [s, 165])["grouped list"][0]


def one(who, g, A, s, arms=ARMS, pieces=PIECES):
    L = names(len(A), s); E = [tuple(map(int, e)) for e in np.argwhere(np.triu(A))]; k = f"ch_{who}_{g}_{s}"; T, miss = {}, {}
    T["direct"] = summary_(who, E, L, s, N, f"{k}_direct")
    for t, r in (("side by side", False), ("random pieces", True)):
        T[t] = "\n".join(cut_(summary_(who, e, L, s, N // pieces, f"{k}_{t}_{pieces}_{i}"), N // pieces) for i, e in enumerate(split(E, pieces, s, r)))
    T["assembled"] = write(who, f"The {pieces} partial briefs below describe separate parts of one knowledge graph that links {len(A)} objects (links have no direction). Merge them into one brief. Using ONLY these partial briefs, {PAPER} Keep the links they state.\n\n" + "\n\n".join(f"PART {i+1}:\n{x}" for i, x in enumerate(T["side by side"].split("\n"))), N, f"{k}_assembled")
    d = cut_(T["direct"], N); T["blind revision"], miss["blind revision"] = revise(who, d, E, L, s, f"{k}_blind", False); T["repaired"], miss["repaired"] = revise(who, d, E, L, s, f"{k}_repaired", True)
    T["repaired twice"], miss["repaired twice"] = revise(who, cut_(T["repaired"], N), E, L, s, f"{k}_twice", True); rows, B = [], []
    for t in ARMS:
        x = cut_(T[t], N) if t != "side by side" and t != "random pieces" else T[t]; n = len(x.split())
        Y = [(t, x), (f"list as long as {t}", listing(E, L, n, s))] + [(f"hub list as long as {t}", cut(hub(A, L), n))]
        for name, y in Y:
            read = name == t or t in ("direct", "side by side", "repaired"); r = W.other("deepseek", A, f"ch_{who}_{g}", s, "chunks", name, y) if read else dict(rep=s, words=len(y.split()))
            r = dict(r, graph=g, writer=who, text=name, full=len(T[t].split())); r["named"], r["named_precision"] = said(y, A, L)
            lst = " as long as " in name
            if lst:                               # known exactly: the list states true links only
                r["kept"], r["precision"] = sum(len(z.split(" is linked to ")[1].replace(" and ", ", ").split(", ")) for z in y.rstrip(".").split(". ")) / len(E), 1.
            if not lst or (s in (0, 90) and t == "direct"):
                P = extracted(y, A, L, f"{who}_{g}_{s}_{name}"); h = sum(A[a, b] for a, b in P); k_, p_ = h / len(E), h / max(1, len(P))
                r.update(dict(kept=k_, precision=p_) if not lst else dict(check_kept=k_, check_precision=p_))
            r["f1"] = 2 * r["kept"] * r["precision"] / (r["kept"] + r["precision"]) if r["kept"] else 0.
            rows.append(r); B += [dict(writer=who, graph=g, rep=s, text=name, brief=y)] if name == t else []
    return rows, B


def go(who, kg, ic, trial=False):
    if trial:
        E = pd.read_csv(Path(kg) / "FB15k-237/train.csv", dtype=str, keep_default_na=False); D = {"trial": grow(sorted(set(zip(E["head"], E["tail"]))), 90)[SIZE]}; J = [("trial", 90)]
    else:
        D = {g: x[SIZE] for g, x in growing(kg, ic).items()}; J = [(g, s) for s in range(REP) for g in D]
    rows, B = [], []
    with ThreadPoolExecutor(3) as ex:
        for j, f in [(j, ex.submit(one, who, j[0], D[j[0]], j[1])) for j in J]:
            try:
                a, b = f.result(); rows += a; B += b; print("done", who, j, flush=True)
            except Exception as e:                           # noqa: BLE001
                print("failed", who, j, type(e).__name__, str(e)[:150], flush=True)
    d = pd.DataFrame(rows)
    if trial:
        print(d[["text", "words", "full", "central", "alike", "between", "named", "named_precision", "kept", "precision", "f1"]].round(2).to_string()); print(*[f"## {b['text']}\n{b['brief'][:700]}\n" for b in B], sep="\n")
    else:
        d.to_csv(OUT / f"chunks_{who}.csv", index=False); (OUT / f"chunks_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "show":
        for g, x in growing(*sys.argv[3:5]).items():
            A = x[SIZE]; E = [tuple(map(int, e)) for e in np.argwhere(np.triu(A))]; L = names(len(A), 0); S, Z = split(E, PIECES, 0), split(E, PIECES, 0, True); n = lambda Q: [len({v for e in q for v in e}) for q in Q]
            print(g, len(A), len(E), "nodes per piece", n(S), "random", n(Z), "list of all links", len(listing(E, L, 10 ** 6, 0).split()), "share in 600 words %.2f" % said(listing(E, L, 600, 0), A, L)[0], flush=True)
    elif sys.argv[1] in ("run", "trial"):
        go(sys.argv[2], *sys.argv[3:5], trial=sys.argv[1] == "trial")
    else:
        d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("chunks_*.csv")) if "tests" not in p.stem]); d["overall"] = d[list(KIN)].mean(axis=1); c = ["words", "kept", "precision", "f1", "overall", *KIN]
        m = d.groupby(["writer", "text"])[c].mean(); m.round(5).to_csv(OUT / "chunks_means.csv"); print(m.round(3).to_string()); print(d[["check_kept", "check_precision"]].dropna().join(d[["kept", "writer"]]).groupby("writer").mean().round(3)); res = []
        PAIRS = [("side by side", "direct"), ("assembled", "side by side"), ("repaired", "blind revision"), ("side by side", "random pieces"), ("assembled", "direct"), ("blind revision", "direct"), ("repaired", "direct"), ("repaired twice", "repaired"), ("repaired", "side by side")] + [(t, f"{l} as long as {t}") for t in ARMS for l in ("list", "hub list")]
        for w, x in d.groupby("writer"):
            for k in c:
                q = x.pivot_table(index=["graph", "rep"], columns="text", values=k)
                for a, b in PAIRS:
                    if a in q and b in q:
                        v = (q[a] - q[b]).dropna().groupby("graph").mean(); res += [dict(writer=w, comparison=f"{a} - {b}", kind=k, diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=flip2(v.values))] if len(v) else []
        r = pd.DataFrame(res); r.round(5).to_csv(OUT / "chunks_tests.csv", index=False); print(r[r.kind.isin(["f1", "kept", "overall"])].round(4).to_string())
