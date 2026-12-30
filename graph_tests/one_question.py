"""Test AE of PROTOCOL_26.md. Usage: python graph_tests/one_question.py show KG ICEWS | run KG ICEWS READER | analyse"""
import sys

_q, sys.argv = sys.argv, sys.argv[:1]
from selected import *                                     # noqa: E402,F403
from selected import C, W, flip2, pick                     # noqa: E402

sys.argv = _q
Z, TWO, OLD4 = 3200, ("alike", "between"), {"neighbours": "neighbours", "random order": "random order", "summary": "summary", "selected": "selected"}
ASK1 = dict(alike="Are these two objects linked to mostly the same other objects?", between="Are many of the possible links between these two sets of objects present in the graph?")


def api_(who):
    a = FreeApi(who); a.max_out = 2000
    if who in ("deepseek", "qwen27"):
        a.extra = dict(reasoning_effort="none")
    return a


def prompt1(A, L, lines, k, x):
    say = lambda v: "[" + ", ".join(L[i] for i in v) + "]" if isinstance(v, list) else L[v]; V = [v for y in x for v in (y if isinstance(y, list) else [y])]
    return f"A graph links {len(A)} objects with invented names. The text below gives all the links of some of these objects. Links have no direction.\n\nTEXT:\n" + "\n".join(lines[L[v]] for v in dict.fromkeys(V)) + f"\n\n{ASK1[k]}\n" + " / ".join(say(v) for v in x) + '\n\nGive a probability (0 to 100). Use the whole range. Return JSON: {"p": number}'


def single(who, A, g, s):
    L = names(len(A), s); lines = {l.split(" ", 1)[0]: l for l in order("full neighbour list", A, L, s).split("\n")}; R, _ = client("gemma"); a = api_(who); out = dict(reader=who, graph=g, rep=s, text="one question at a time"); w = []
    for k in TWO:
        Q = cases(A, s)[k]; p = []
        for i, (x, _) in enumerate(Q):
            t = prompt1(A, L, lines, k, x); w.append(len(t.split())); p.append(float(tries(R, a, W.SYS, t, f"one_{g}_{s}_{k}_{i}", lambda y: isinstance(y.get("p"), (int, float)))["p"]))
        out[k] = auc(p, [y for _, y in Q])
    return out | dict(words=np.mean(w))


def texts_(A, g, s):
    L = names(len(A), s); return {"neighbours": order("full neighbour list", A, L, s), "random order": order("random order", A, L, s), "summary": C.summary(A, g, Z, s), "selected": pick(A, s, False)}


def listed(who, A, g, s):
    """The four texts, scored one answer at a time (deepseek: the three cached answers of tests AC and AD)."""
    Q, L = cases(A, s), names(len(A), s); R, _ = client("gemma"); a = api_(who); out = []; ok = lambda x: all(isinstance(x.get(c), list) and len(x[c]) == len(Q[k]) for c, k in zip("abc", KIN))
    for t, x in texts_(A, g, s).items():
        Y = [tries(R, a, W.SYS, question(x, Q, L), f"oth2_{g}_{Z}_grow_{s}_{t}_{i}", ok) for i in range(W.READS.get(who, 1))]
        out.append(dict(reader=who, graph=g, rep=s, text=t, words=len(x.split()), **{k: np.mean([auc([float(v) for v in y[c]], [z for _, z in Q[k]]) for y in Y]) for c, k in zip("abc", KIN)}))
    return out


def analyse():
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("one_question_*.csv")) if "tests" not in p.stem]); d["two"] = d[list(TWO)].mean(axis=1); print(d.groupby(["reader", "text"])[["words", "two", *TWO, "central"]].mean().round(3).to_string()); res = []
    for who, y in d.groupby("reader"):
        for k in ("two", *TWO):
            w = y.pivot_table(index=["graph", "rep"], columns="text", values=k)
            for a, b in (("one question at a time", "neighbours"), ("one question at a time", "selected"), ("neighbours", "summary"), ("neighbours", "random order"), ("selected", "neighbours")):
                v = (w[a] - w[b]).dropna().groupby("graph").mean(); res.append(dict(reader=who, kind=k, comparison=f"{a} - {b}", diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=flip2(v.values)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "one_question_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "analyse":
        analyse(); sys.exit()
    D = {g: d[Z] for g, d in growing(*sys.argv[2:4]).items()}
    if sys.argv[1] == "show":
        A = D["wordnet0"]; L = names(len(A), 0); lines = {l.split(" ", 1)[0]: l for l in order("full neighbour list", A, L, 0).split("\n")}; Q = cases(A, 0); print(prompt1(A, L, lines, "alike", Q["alike"][0][0])); print(prompt1(A, L, lines, "between", Q["between"][0][0])[:900]); sys.exit()
    who = sys.argv[4]; rows = []
    with ThreadPoolExecutor(6) as ex:
        F = [(("listed", g, s), ex.submit(listed, who, D[g], g, s)) for s in range(REPS) for g in D] + [(("single", g, s), ex.submit(single, who, D[g], g, s)) for s in range(REPS) for g in D]
        for j, f in F:
            try:
                r = f.result(); rows += r if isinstance(r, list) else [r]
            except Exception as e:                           # noqa: BLE001
                print("failed", j, type(e).__name__, str(e)[:120], flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"one_question_{who}.csv", index=False)
