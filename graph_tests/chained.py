"""Test AF of PROTOCOL_27.md. Usage: python graph_tests/chained.py show KG ICEWS | run KG ICEWS | slow KG ICEWS | analyse"""
import sys
import threading

_c, sys.argv = sys.argv, sys.argv[:1]
import api as API                                          # noqa: E402
from one_question import *                                 # noqa: E402,F403
from one_question import C, W, flip2, api_                 # noqa: E402

sys.argv = _c
API.GATE = threading.Semaphore(2)                          # the free service is shared by more users that day
Z8, STEPS, PER = 800, (1, 2, 3), 8
TEXTS3 = ("whole graph", "summary", "useful links")


def dist(A):
    n = len(A); D = np.full((n, n), 99); np.fill_diagonal(D, 0); R = np.eye(n, dtype=bool)
    for k in range(1, 9):
        N = (R @ A.astype(bool)) | R; D[N & ~R] = k; R = N
    return D


def ask3(A, s):
    """For k steps: pairs at distance k, each with a pair further away and as close as possible in degrees."""
    rng = np.random.default_rng([s, 181]); D, d = dist(A), A.sum(1); a, b = np.triu_indices(len(A), 1); lo, hi = np.minimum(d[a], d[b]), np.maximum(d[a], d[b]); Q = {}
    for k in STEPS:
        T, F, used = np.flatnonzero(D[a, b] == k), np.flatnonzero((D[a, b] > k) & (D[a, b] < 99)), set(); out = []
        gap = lambda t: np.abs(np.log(lo[F] / lo[t])) + np.abs(np.log(hi[F] / hi[t]))
        for t in rng.permutation(T):
            if len(out) == 2 * PER:
                break
            g = gap(t); c = [f for f in F[g <= max(g.min(), .25)] if f not in used]
            if g.min() > .5 or not c:
                continue
            f = int(c[rng.integers(len(c))]); used.add(f); out += [((int(a[t]), int(b[t])), 1), ((int(a[f]), int(b[f])), 0)]
        Q[k] = [out[i] for i in rng.permutation(len(out))]
    return Q


def near(A, L, lines, x):
    V = list(dict.fromkeys([*x, *[int(v) for u in x for v in np.flatnonzero(A[u])]])); return "\n".join(lines[L[v]] for v in V)


def ask_(k, x, L):
    return f"Can one go from {L[x[0]]} to {L[x[1]]} by following at most {k} link{'s' * (k > 1)}" + (", passing through other objects" if k > 1 else "") + "?"


def one3(j):
    A, g, t, k, i, x, y, text, L = j; R, _ = client("gemma")
    p = f"A graph links {len(A)} objects with invented names. The text below describes it and may leave many of its links out. Links have no direction.\n\nTEXT:\n{text}\n\n{ask_(k, x, L)}\n\nGive the probability (0 to 100) that the answer is yes. Use the whole range. Return JSON: {{\"p\": number}}"
    v = float(tries(R, api_("deepseek"), W.SYS, p, f"chain_{g}_{t}_{k}_{i}", lambda z: isinstance(z.get("p"), (int, float)))["p"]); return dict(graph=g, text=t, steps=k, case=i, truth=y, p=v, words=len(text.split()))


def material3(D):
    B = {(b["graph"], b["links"], b["rep"]): b["brief"] for b in json.load(open(OUT / "growing_texts.json"))}
    for g, A in D.items():
        L = names(len(A), 0); w = order("full neighbour list", A, L, 0); lines = {l.split(" ", 1)[0]: l for l in w.split("\n")}; yield g, A, L, lines, {"whole graph": w, "summary": B[g, Z8, 0]}, ask3(A, 0)


def scores(d):
    return d.groupby(["graph", "text", "steps"]).apply(lambda x: auc(list(x.p), list(x.truth)), include_groups=False).rename("auc").reset_index()


def analyse(f="chained"):
    d = pd.read_csv(OUT / f"{f}.csv"); m = scores(d); print(m.pivot_table(index="text", columns="steps", values="auc").round(3).to_string()); print(d.groupby("text").words.mean().round(0).to_dict(), d.groupby(["text", "truth"]).p.mean().round(0).to_dict()); w = m.set_index(["graph", "text", "steps"]).auc.unstack(["text", "steps"]); T = list(dict.fromkeys(m.text)); res = []
    ch = {t: (w[t][2] + w[t][3]) / 2 for t in T}; add = lambda n, v: res.append(dict(comparison=n, diff=v.mean(), above=int((v > 0).sum()), graphs=v.notna().sum(), p=flip2(v.dropna().values)))
    for a, b in [(a, b) for a, b in (("whole graph", "summary"), ("useful links", "whole graph"), ("useful links", "summary"), ("whole graph", "random order")) if a in T and b in T]:
        add(f"{a} - {b}, two and three steps", ch[a] - ch[b]); [add(f"{a} - {b}, {k} step", w[a][k] - w[b][k]) for k in STEPS]
    for t in T:
        add(f"{t}: one step - three steps", w[t][1] - w[t][3]); [add(f"{t}: above chance, {k} step", w[t][k] - .5) for k in STEPS]
    if "useful links" in T:
        add("fall from one to three steps, whole graph - useful links", (w["whole graph"][1] - w["whole graph"][3]) - (w["useful links"][1] - w["useful links"][3]))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / f"{f}_tests.csv", index=False); print(r.round(4).to_string())


def slow3(j):
    A, g, t, h, text, L, Q = j; R, api = client("qwen35"); api.max_out = 16000; F = [(k, i, x, y) for k in STEPS for i, (x, y) in enumerate(Q[k])]; F = [F[i] for i in np.random.default_rng(191).permutation(len(F))][12 * h:12 * h + 12]
    p = f"A graph links {len(A)} objects with invented names. The text below describes it and may leave many of its links out. Links have no direction.\n\nTEXT:\n{text}\n\nFor each question, give the probability (0 to 100) that the answer is yes. Use the whole range.\n\n" + "\n".join(f"{n+1}. {ask_(k, x, L)}" for n, (k, _, x, _) in enumerate(F)) + f'\n\nReturn JSON: {{"p": [{len(F)} numbers, in order]}}'
    v = tries(R, api, W.SYS, p, f"chain12_{g}_{t}_{h}", lambda z: isinstance(z.get("p"), list) and len(z["p"]) == len(F), 4)["p"]; return [dict(graph=g, text=t, steps=k, case=i, truth=y, p=float(q), words=len(text.split())) for (k, i, x, y), q in zip(F, v)]


if __name__ == "__main__":
    if sys.argv[1] == "analyse":
        analyse(); sys.exit()
    D = {g: d[Z8] for g, d in growing(*sys.argv[2:4]).items()}
    if sys.argv[1] == "show":
        for g, A, L, lines, T, Q in material3(D):
            d = A.sum(1); print(g, len(A), {k: (len(q), "degree only %.2f" % auc([d[x[0]] * d[x[1]] for x, _ in q], [y for _, y in q]), "useful words", int(np.mean([len(near(A, L, lines, x).split()) for x, _ in q]))) for k, q in Q.items()}, "whole", len(T["whole graph"].split()))
    elif sys.argv[1] == "run":
        J = [(A, g, t, k, i, x, y, T.get(t) or near(A, L, lines, x), L) for g, A, L, lines, T, Q in material3(D) for t in TEXTS3 for k, q in Q.items() for i, (x, y) in enumerate(q)]; print(len(J), "calls", flush=True)
        with ThreadPoolExecutor(2) as ex:
            pd.DataFrame(ex.map(one3, J)).to_csv(OUT / "chained.csv", index=False)
        analyse()
    elif sys.argv[1] == "slow":
        rows = []
        with ThreadPoolExecutor(2) as ex:
            for j, f in [((g, t, h), ex.submit(slow3, (A, g, t, h, T[t], L, Q))) for g, A, L, lines, T, Q in material3(D) for t in TEXTS3[:2] for h in range(4)]:
                try:
                    rows += f.result()
                except Exception as e:                       # noqa: BLE001
                    print("failed", j, type(e).__name__, str(e)[:120], flush=True)
        pd.DataFrame(rows).to_csv(OUT / "chained_slow.csv", index=False); analyse("chained_slow")
