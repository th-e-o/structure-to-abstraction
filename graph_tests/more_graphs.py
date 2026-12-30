"""Test X of PROTOCOL_19.md. Usage: python graph_tests/more_graphs.py show DATA | run DATA | analyse"""
import sys

_x, sys.argv = sys.argv, sys.argv[:1]
import other_reader as W                                   # noqa: E402
from other_reader import *                                 # noqa: E402,F403

sys.argv = _x
NEW = {**{f"kinship{i}": ("Kinship, one relation", i) for i in (0, 2, 3, 4)}, **{f"freebase{i}": ("FB15k-237", i) for i in (2, 3)}, **{f"umls{i}": ("UMLS, one relation", i) for i in (0, 2)}}


def load8(data):
    G = {(n, s): A for n, s, A in graphs(data)}; out = {}
    for k, key in NEW.items():
        A = G[key]; out[k] = (A, max(200, int(round(.42 * len(" ".join(hub(A, names(len(A), 0))).split()), -1))))
    return out


def job8(g, s, t, A, w):
    L = names(len(A), s); R, api = client("qwen35"); rng = np.random.default_rng([s, 135]); E = [tuple(map(int, e)) for e in rng.permutation(np.argwhere(np.triu(A)))]; V = rng.permutation(len(A)); lo = w - 20
    p = (f"This knowledge graph links {len(A)} objects. NODES are the objects; EDGES are the links (they have no direction). Using ONLY this graph, {R.TASK['paper'] if t == 'paper' else ABSTRACT}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n" + "\n".join(f"{L[a]} -- {L[b]}" for a, b in E)
         + (CONDENSED + "\n".join(program(A, L)) if t != "paper" else "") + f'\n\nReturn JSON: {{"brief": "<{lo}-{w} word brief>"}}')
    b = tries(R, api, R.BRIEF_SYS["paper"].replace("950-1050", f"{lo}-{w}"), p, f"more_{g}_{s}_{t}", lambda x: len(str(x.get("brief", "")).split()) >= .4 * w)["brief"]; b = " ".join(b.split()[:w]); n = len(b.split())
    F = [tuple(map(int, e)) for e in np.argwhere(np.triu(A))]; T = {t: b, f"grouped list for {t}": lists(L, F, n, [s, 137])["grouped list"][0]}
    if t != "paper":
        T |= {"list by hub": cut(hub(A, L), n), "program": cut(program(A, L), n), "no text": ""}
    return [W.other("deepseek", A, g, s, "qwen35", k, x) for k, x in T.items()], dict(graph=g, rep=s, text=t, brief=b)


def analyse():
    d = pd.read_csv(OUT / "more_graphs.csv"); d["two"] = d[["alike", "between"]].mean(axis=1); d["overall"] = d[list(KIN)].mean(axis=1); res = []; print(d.pivot_table(index="graph", columns="text", values="two").round(3).to_string()); print(d.groupby(["graph", "text"]).size().unstack().to_string())
    for k in ("two", "overall", *KIN):
        w = d.pivot_table(index=["graph", "rep"], columns="text", values=k)
        for a, b in (("condensed first", "grouped list for condensed first"), ("condensed first", "list by hub"), ("condensed first", "program"), ("condensed first", "paper"), ("paper", "grouped list for paper"), ("paper", "no text")):
            v = (w[a] - w[b]).dropna().groupby("graph").mean(); res.append(dict(comparison=f"{a} - {b}", kind=k, diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=W.flip2(v.values)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "more_graphs_tests.csv", index=False); print(r.round(4).to_string())


def flip2(v):
    n = len(v); S = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1); return (np.abs(S @ v) >= abs(v.sum()) - 1e-9).mean()


W.flip2 = flip2
if __name__ == "__main__":
    if sys.argv[1] == "show":
        for g, (A, w) in load8(sys.argv[2]).items():
            Q = cases(A, 0); print(g, len(A), "nodes", A.sum() // 2, "links", w, "words; cases", {k: (len(v), sum(y for _, y in v)) for k, v in Q.items()})
    elif sys.argv[1] == "run":
        D = load8(sys.argv[2]); rows, B = [], []; J = [(g, s, t, *D[g]) for s in range(8) for g in D for t in WRITTEN]
        with ThreadPoolExecutor(6) as ex:
            for j, f in [(j[:3], ex.submit(job8, *j)) for j in J]:
                try:
                    a, b = f.result(); rows += a; B.append(b)
                except Exception as e:                       # noqa: BLE001
                    print("failed", j, type(e).__name__, str(e)[:100], flush=True)
        pd.DataFrame(rows).to_csv(OUT / "more_graphs.csv", index=False); (OUT / "more_graphs_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); analyse()
    else:
        analyse()
