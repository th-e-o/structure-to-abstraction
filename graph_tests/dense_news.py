"""Test R of PROTOCOL_12.md; with a last argument "invented", test S of PROTOCOL_13.md. Usage: python graph_tests/dense_news.py show DIR | run WRITER DIR | analyse   (DIR as in events.py)"""
import sys

_r, sys.argv = sys.argv, sys.argv[:1]
from events import *                                       # noqa: E402,F403
from rules import AGAIN, CONDENSED, ask, cut, hub, program # noqa: E402
from replicate import tries                                # noqa: E402
from maths import invented                                 # noqa: E402

sys.argv = _r
INV = sys.argv[-1] == "invented"; TAG = "denseinv" if INV else "dense"
COMPUTED, WRITTEN = ("no text", "hub list", "program", "tolerant"), ("paper", "guided", "condensed first", "tolerant first")
if INV:
    COMPUTED, WRITTEN = COMPUTED[:3], ("paper", "condensed first")


def INVENT(n, s):
    w = list(invented(list(range(n))).values()); return [w[i] for i in np.random.default_rng([s, 113]).permutation(n)]


def graphs_(d):
    T = load(d); names = {e["id"]: e["name"] for e in json.load(open(Path(d) / "meta.json"))["entity2idx"]}; E = sorted({(min(h, o), max(h, o)) for h, o, _ in T}); deg = {}
    for e in E:
        for v in e:
            deg[v] = deg.get(v, 0) + 1
    top = set(sorted(deg, key=lambda v: (-deg[v], v))[:100]); core = adjacency([e for e in E if set(e) <= top]); out = [("core", s, core) for s in range(10)] + [("year", s, adjacency(walk(E, s))) for s in range(10)]
    return [(k, s, A, INVENT(len(V), s) if INV else [names[v] for v in V]) for k, s, (A, V) in out]


def read(text, q, L):
    head = ("A graph links objects with invented names. Links have no direction. " if INV else "A graph links political actors that interacted in 2014, according to press reports. Links have no direction. ") + ("The text below describes it and may leave many of its links out.\n\nTEXT:\n" + text if text else "No description of it is available.")
    return head + "\n\nFor each pair, give the probability (0 to 100) that the graph contains a direct link between the two " + ("objects" if INV else "actors") + ". Use what is stated, what can be inferred from it, and general knowledge. Use the whole range.\n\nPAIRS:\n" + "\n".join(f"{i+1}. {L[a]} / {L[b]}" for i, (a, b, _) in enumerate(q)) + f'\n\nReturn JSON: {{"p": [{len(q)} numbers, in order]}}'


def one_text(who, k, s, A, L, t):
    R, api = client(who); reader = client("qwen35")[1]; q = ask(A, s)
    if t == "no text":
        text = ""
    elif t in COMPUTED:
        text = cut({"hub list": hub, "program": program, "tolerant": program2}[t](A, L), 1000)
    else:
        rng = np.random.default_rng([s, 111]); E = [tuple(map(int, e)) for e in rng.permutation(np.argwhere(np.triu(A)))]; V = rng.permutation(len(A)); more = {"condensed first": lambda: CONDENSED + "\n".join(program(A, L)), "tolerant first": lambda: CONDENSED.replace("complete and exact", "approximate, exceptions not listed") + "\n".join(program2(A, L))}.get(t, lambda: "")()
        p = (f"This knowledge graph links {len(A)} {"objects with invented names" if INV else "political actors that interacted in 2014"}. NODES are the {"objects" if INV else "actors"}; EDGES are the links (they have no direction). Using ONLY this graph, {R.TASK['paper'] if t == 'paper' else ABSTRACT}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n" + "\n".join(f"{L[a]} -- {L[b]}" for a, b in E) + more + '\n\nReturn JSON: {"brief": "<950-1000 word brief>"}')
        text = " ".join(tries(R, api, R.BRIEF_SYS["paper"], p, f"{TAG}_{k}_{s}_{t}", lambda x: len(str(x.get("brief", "")).split()) >= 500)["brief"].split()[:1000])
    p = [float(v) for h in (0, 40) for v in tries(R, reader, READER, read(text, q[h:h + 40], L), f"{TAG}_{who if t in WRITTEN else ''}_{k}_{s}_{t}_{h}", lambda x: len(x.get("p", [])) == 40)["p"]]
    return dict(writer=who if t in WRITTEN else "-", graph=k, sample=s, text=t, words=len(text.split()), auc=auc(p, [y for *_, y in q])), dict(writer=who if t in WRITTEN else "-", graph=k, sample=s, text=t, brief=text)


def run(who, d):
    G = graphs_(d); rows, B = [], []
    with ThreadPoolExecutor(6) as ex:
        for j, f in [((k, s, t), ex.submit(one_text, who, k, s, A, L, t)) for k, s, A, L in G for t in (WRITTEN + (COMPUTED if who == "qwen35" else ()))]:
            try:
                a, b = f.result(); rows.append(a); B.append(b)
            except Exception as e:                           # noqa: BLE001
                print("failed", j, type(e).__name__, str(e)[:100], flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"{TAG}_{who}.csv", index=False); (OUT / f"{TAG}_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")


def analyse():
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob(TAG + "_*.csv")) if p.stem[len(TAG) + 1:] not in ("tests", "means")]); m = d.groupby(["graph", "writer", "text"]).agg(n=("auc", "size"), auc=("auc", "mean"), words=("words", "mean")); m.round(5).to_csv(OUT / f"{TAG}_means.csv"); print(m.round(3).to_string()); res = []
    for k, x in d.groupby("graph"):
        c = x[x.writer == "-"].pivot(index="sample", columns="text", values="auc"); add = lambda w, n, v: res.append(dict(graph=k, writer=w, comparison=n, diff=v.dropna().mean(), sd=v.std(), n=v.notna().sum(), p=flip(v.dropna())))
        for t in [t for t in ("program", "tolerant") if t in c]:
            add("-", f"{t} - hub list", c[t] - c["hub list"])
        for w, y in x[x.writer != "-"].groupby("writer"):
            y = y.pivot(index="sample", columns="text", values="auc")
            for a, b in [(a, "paper") for a in ("condensed first", "tolerant first", "guided") if a in y]:
                add(w, f"{a} - {b}", y[a] - y[b])
            for t in WRITTEN:
                add(w, f"{t} - hub list", y[t] - c["hub list"])
            add(w, "paper - no text", y["paper"] - c["no text"])
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / f"{TAG}_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        from perfect import says
        for k, s, A, L in graphs_(sys.argv[2]):
            if s < 2 and (k, s) != ("core", 1):
                p, c, x = condense(A); b1, b, lab = blocks(A, 16, 4); null = [condense(rewire(A, r))[:2] for r in range(1, 4)]; nb = [1 - b_ / o_ for o_, b_, _ in (blocks(rewire(A, r), 16, 4) for r in range(1, 4))]
                print(k, s, len(A), "nodes", A.sum() // 2, "links; names saved %.3f, rewired %.3f; bits %.3f, rewired %.3f; groups %d" % (1 - c / p, np.mean([1 - v / u for u, v in null]), 1 - b / b1, np.mean(nb), lab.max() + 1)); print(cut(program2(A, L), 1000)[:700], "\n", len(cut(hub(A, L), 1000).split()), len(cut(program(A, L), 1000).split()), len(cut(program2(A, L), 1000).split()))
    elif sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3])
    else:
        analyse()
