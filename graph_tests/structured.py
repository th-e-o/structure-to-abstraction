"""Test V of PROTOCOL_16.md. Usage: python graph_tests/structured.py show DATA | run WRITER DATA | analyse"""
import sys

_t, sys.argv = sys.argv, sys.argv[:1]
from rules import *                                        # noqa: E402,F403
from condense import graphs                                # noqa: E402
from replicate import tries                                # noqa: E402

sys.argv = _t
PICK = {"kinship": ("Kinship, one relation", 1, 400), "freebase": ("FB15k-237", 1, 600)}; K = 12; KIN = ("central", "alike", "between"); WRITTEN = ("paper", "condensed first")


def load(data):
    G = {(n, s): A for n, s, A in graphs(data)}; return {k: (G[n, s], w) for k, (n, s, w) in PICK.items()}


def cases(A, s):
    rng = np.random.default_rng([s, 131]); n = len(A); d = A.sum(1); I = A @ A; J = I / np.maximum(d[:, None] + d - I, 1); u = np.triu_indices(n, 1); hi, mid = np.quantile(J[u], .9), np.median(J[u]); pick = lambda x: x[int(rng.integers(len(x)))]
    top = sorted(range(n), key=lambda v: (-d[v], v)); low = [v for v in top[K:] if d[v] < d[top[K - 1]]]; Q = dict(central=[((v,), 1) for v in top[:K]] + [((int(v),), 0) for v in rng.choice(low, K, replace=False)]); T, F, used = [], [], set()
    for a in map(int, rng.permutation(n)):
        b = [v for v in range(n) if v != a and J[a, v] >= hi and J[a, v] > 0]; c = [v for v in range(n) if v != a and J[a, v] <= mid]
        if b and c and len(T) < K:
            b = pick(b); g = min(abs(d[v] - d[b]) for v in c); c = pick([v for v in c if abs(d[v] - d[b]) == g])
            if not {frozenset((a, b)), frozenset((a, c))} & used:
                used |= {frozenset((a, b)), frozenset((a, c))}; T.append(((a, b), 1)); F.append(((a, c), 0))
    Q["alike"] = T + F; S = [[v] + [w for w in sorted(range(n), key=lambda w: (-J[v, w], w)) if w != v][:4] for v in range(n)]; P = []
    for _ in range(3000):
        a, b = (int(v) for v in rng.integers(n, size=2))
        if a < b and not set(S[a]) & set(S[b]):
            P.append((A[np.ix_(S[a], S[b])].mean(), d[S[a] + S[b]].mean(), a, b))
    P = list(dict.fromkeys(P)); x = [p[0] for p in P]; hi, mid = np.quantile(x, .9), np.median(x); H = [p for p in P if p[0] >= hi and p[0] > mid][:K]; low = [p for p in P if p[0] <= mid]; B = []
    for p in H:
        q = min(low, key=lambda q: abs(q[1] - p[1])); low.remove(q); B += [((S[p[2]], S[p[3]]), 1), ((S[q[2]], S[q[3]]), 0)]
    Q["between"] = B
    return {k: [v[i] for i in rng.permutation(len(v))] for k, v in Q.items()}


def question(text, Q, L):
    n = len(L); say = lambda v: "[" + ", ".join(L[i] for i in v) + "]" if isinstance(v, list) else L[v]; block = lambda k: "\n".join(f"{i+1}. " + " / ".join(say(v) for v in x) for i, (x, _) in enumerate(Q[k]))
    head = f"A graph links {n} objects with invented names. The text below describes it and may leave many of its links out. Links have no direction.\n\nTEXT:\n{text}" if text else f"A graph links {n} objects with invented names. No description of it is available."
    return (head + f"\n\nGive probabilities (0 to 100) for the three lists below. Use what is stated and what can be inferred from it. Use the whole range.\n\nLIST A. Is this object among the {K} most linked objects of the graph?\n" + block("central")
            + "\n\nLIST B. Are these two objects linked to mostly the same other objects?\n" + block("alike") + "\n\nLIST C. Are many of the possible links between these two sets of objects present in the graph?\n" + block("between")
            + f'\n\nReturn JSON: {{"a": [{len(Q["central"])} numbers], "b": [{len(Q["alike"])} numbers], "c": [{len(Q["between"])} numbers]}}, each in order.')


def names(n, s):
    w = list(invented(list(range(n))).values()); return [w[i] for i in np.random.default_rng([s, 133]).permutation(n)]


def read_(tag, text, Q, L):
    R, api = client("qwen35"); x = tries(R, api, "You answer questions about a graph you cannot see. Return strict JSON only.", question(text, Q, L), tag, lambda x: all(isinstance(x.get(c), list) and len(x[c]) == len(Q[k]) for c, k in zip("abc", KIN)))
    return {k: auc([float(v) for v in x[c]], [y for _, y in Q[k]]) for c, k in zip("abc", KIN)}


def job(who, g, s, t, A, w):
    L = names(len(A), s); Q = cases(A, s); row = lambda t, x: dict(writer=who, graph=g, rep=s, text=t, words=len(x.split()), **read_(f"str_{who}_{g}_{s}_{t}", x, Q, L))
    if who == "-":
        return [row(t, "" if t == "no text" else cut(program(A, L), w))], None
    R, api = client(who); rng = np.random.default_rng([s, 135]); E = [tuple(map(int, e)) for e in rng.permutation(np.argwhere(np.triu(A)))]; V = rng.permutation(len(A)); lo = w - 20
    p = (f"This knowledge graph links {len(A)} objects. NODES are the objects; EDGES are the links (they have no direction). Using ONLY this graph, {R.TASK['paper'] if t == 'paper' else ABSTRACT}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n" + "\n".join(f"{L[a]} -- {L[b]}" for a, b in E)
         + (CONDENSED + "\n".join(program(A, L)) if t != "paper" else "") + f'\n\nReturn JSON: {{"brief": "<{lo}-{w} word brief>"}}')
    b = tries(R, api, R.BRIEF_SYS["paper"].replace("950-1050", f"{lo}-{w}"), p, f"str_{g}_{s}_{t}", lambda x: len(str(x.get("brief", "")).split()) >= .4 * w)["brief"]; full = len(b.split()); b = " ".join(b.split()[:w])
    r = [row(t, b), row(f"list as long as {t}", cut(hub(A, L), len(b.split())))]; r[0]["full"] = full
    return r, dict(writer=who, graph=g, rep=s, text=t, brief=b)


def run(who, data, reps=20):
    D = load(data); rows, B = [], []; js = [(who, g, s, t, A, w) for s in range(reps) for g, (A, w) in D.items() for t in (("no text", "program") if who == "-" else WRITTEN)]
    with ThreadPoolExecutor(5) as ex:
        for j, f in [(j, ex.submit(job, *j)) for j in js]:
            try:
                a, b = f.result(); rows += a; B += [b] if b else []
            except Exception as e:                           # noqa: BLE001
                print("failed", j[:4], type(e).__name__, str(e)[:100], flush=True)
    n = "none" if who == "-" else who; pd.DataFrame(rows).to_csv(OUT / f"structured_{n}.csv", index=False)
    if B:
        (OUT / f"structured_{n}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")


def analyse():
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("structured_*.csv")) if p.stem[11:] not in ("means", "tests")]); d["overall"] = d[list(KIN)].mean(axis=1); c = [*KIN, "overall"]
    m = d.groupby(["graph", "writer", "text"]).agg(n=("rep", "size"), words=("words", "mean"), **{k: (k, "mean") for k in c}); m.round(5).to_csv(OUT / "structured_means.csv"); print(m.round(3).to_string()); res = []; none = d[d.text == "no text"].set_index(["graph", "rep"]); prog = d[d.text == "program"].set_index(["graph", "rep"])
    for (g, w), x in d[d.writer != "-"].groupby(["graph", "writer"]):
        P = {t: y.set_index("rep")[c] for t, y in x.groupby("text")}
        for t in WRITTEN:
            for n, q in ((f"{t} - list as long", P[t] - P[f"list as long as {t}"]), (f"{t} - no text", P[t] - none.loc[g][c]), (f"{t} - program", P[t] - prog.loc[g][c])) if t in P else ():
                res += [dict(graph=g, writer=w, comparison=n, kind=k, diff=q[k].mean(), sd=q[k].std(), n=q[k].notna().sum(), p=flip(q[k].dropna())) for k in (c if "list" in n else ["overall"])]
        if len(P) == 4:
            q = P["condensed first"] - P["paper"]; res.append(dict(graph=g, writer=w, comparison="condensed first - paper", kind="overall", diff=q.overall.mean(), sd=q.overall.std(), n=q.overall.notna().sum(), p=flip(q.overall.dropna())))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "structured_tests.csv", index=False); print(r[(r.kind == "overall")].round(4).to_string()); print(r[r.kind != "overall"].pivot_table(index=["graph", "writer", "comparison"], columns="kind", values=["diff", "p"]).round(3).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        for g, (A, w) in load(sys.argv[2]).items():
            L = names(len(A), 0); d = A.sum(1); print(g, len(A), A.sum() // 2, "words: list %d, program %d" % (len(" ".join(hub(A, L)).split()), len(" ".join(program(A, L)).split())))
            for s in range(3):
                Q = cases(A, s); print({k: (len(v), sum(y for _, y in v)) for k, v in Q.items()}, "degree only: alike %.2f between %.2f" % (auc([d[x[1]] for x, _ in Q["alike"]], [y for _, y in Q["alike"]]), auc([d[x[0] + x[1]].mean() for x, _ in Q["between"]], [y for _, y in Q["between"]])),
                               "densities", round(np.mean([A[np.ix_(*x)].mean() for x, y in Q["between"] if y]), 2), round(np.mean([A[np.ix_(*x)].mean() for x, y in Q["between"] if not y]), 2))
            print(question("X", cases(A, 0), L)[:700])
    elif sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3])
    else:
        analyse()
