"""Test F of PROTOCOL_3.md: round 1 (reader, 256 nodes, 1,000 words) and test A (invented names) on free models.
Usage: python graph_tests/replicate.py MODEL [reps] | analyse"""
import sys
from concurrent.futures import ThreadPoolExecutor

_f, sys.argv = sys.argv, sys.argv[:1]
from reader import *                                       # noqa: E402,F403
from maths import EXTRACT, closure, fill, world            # noqa: E402

sys.argv = _f


def tries(R, api, system, prompt, tag, ok, n=6):
    for k in range(n):
        x = R.parse(api.chat(system, prompt + "\n\nReminder: exactly the requested JSON, complete, and nothing else." * k, f"{tag}_{k}"))
        if ok(x):
            return x
    raise ValueError("wrong format " + tag)


def news(R, api, r):
    f, L, V = O.features(64); q = questions(f, 64, r); rng = np.random.default_rng([64, r, 2]); E = [tuple(map(int, e)) for e in f[["i", "j"]].values]; E = [E[i] for i in rng.permutation(len(E))]; V = [V[i] for i in rng.permutation(len(V))]
    brief = tries(R, api, R.BRIEF_SYS["paper"], write_prompt(R, "paper", L, f, V, E, LENGTHS[1000]), f"news_{r}", lambda x: len(str(x.get("brief", "")).split()) >= 500)["brief"]
    n = len(brief.split()); T = {"no text": "", "synthesis": brief, **{k: v[0] for k, v in lists(L, E, n, [64, r, 1000, 3]).items()}}; out = []
    for t, text in T.items():
        p = [float(v) for h in (0, 40) for v in tries(R, api, READER, read_prompt(text, q[h:h + 40], L), f"news_{r}_{t}_{h}", lambda x: len(x.get("p", [])) == 40)["p"]]
        out.append(dict(test="news reader", rep=r, text=t, words=len(text.split()), score=auc(p, [y for *_, y in q])))
    return out


def logic(R, api, r):
    cov, E = world("invented"); rng = np.random.default_rng([r, 5, False]); V = sorted({v for e in E for v in e}); V = [V[i] for i in rng.permutation(len(V))]; e = [E[i] for i in rng.permutation(len(E))]
    q = (f"This knowledge graph spans: four invented fields of mathematics. NODES are variables/entities; EDGES are the stated relationships. Using ONLY this graph, {R.TASK['paper']}\n\nNODES:\n{', '.join(V)}\n\nEDGES:\n"
         + "\n".join(f"{a} --implies--> {b}" for a, b in e) + '\n\nReturn JSON: {"brief": "<180-220 word brief>"}')
    brief = tries(R, api, R.BRIEF_SYS["paper"].replace("950-1050", "180-220"), q, f"logic_{r}", lambda x: len(str(x.get("brief", "")).split()) > 100)["brief"]; n = len(brief.split()); out = []; low = {v.lower(): v for v in V}; S = set(E)
    for t, text in (("synthesis", brief), ("random list", fill(e, n)), ("program", fill([cov[i] for i in rng.permutation(len(cov))], n))):
        x = tries(R, api, EXTRACT[0], EXTRACT[1].format(names=", ".join(V), text=text), f"logic_{r}_{t}", lambda x: isinstance(x.get("pairs"), list))["pairs"]
        A = {(low.get(str(y[0]).lower()), low.get(str(y[1]).lower())) for y in x if len(y) == 2} & S; true = {tuple(z.rstrip(".").split(" implies ")) for z in text.split(". ")} if t != "synthesis" else None
        out.append(dict(test="logic", rep=r, text=t, words=len(text.split()), score=len(closure(A)) / len(S) if A else 0, stated=len(A) / len(S), extractor_recall=len(true & A) / len(true) if true else np.nan))
    return out


def analyse():
    d = pd.concat([pd.read_csv(f).assign(model=f.stem[10:]) for f in sorted(OUT.glob("replicate_*.csv")) if f.stem[10:] not in ("means", "tests")]); m = d.groupby(["test", "model", "text"]).agg(n=("score", "size"), score=("score", "mean"), sd=("score", "std"), words=("words", "mean"), extractor_recall=("extractor_recall", "mean"))
    m.round(5).to_csv(OUT / "replicate_means.csv"); print(m.round(3).to_string()); res = []
    for (t, k), x in d.groupby(["test", "model"]):
        w = x.pivot(index="rep", columns="text", values="score")
        for a, b in (("synthesis", "random list"), ("synthesis", "no text"), ("synthesis", "grouped list"), ("synthesis", "program")):
            if a in w and b in w:
                v = (w[a] - w[b]).dropna(); s = np.random.default_rng(0).choice([-1, 1], (20000, len(v))); res.append(dict(test=t, model=k, comparison=f"{a} - {b}", diff=v.mean(), sd=v.std(), n=len(v), p=(1 + (abs(s @ v.values) >= abs(v.sum()) - 1e-9).sum()) / 20001))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "replicate_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "analyse":
        analyse(); sys.exit()
    who = sys.argv[1]; reps = int(sys.argv[2]) if len(sys.argv) > 2 else 10; R, api = client(who); rows = []
    with ThreadPoolExecutor(6) as ex:
        for f in [ex.submit(j, R, api, r) for r in range(reps) for j in (logic, news)]:
            try:
                rows += f.result()
            except Exception as e:                           # noqa: BLE001
                print("failed", type(e).__name__, str(e)[:120], flush=True)
    d = pd.DataFrame(rows); print(d.groupby(["test", "text"]).agg(n=("score", "size"), score=("score", "mean"), words=("words", "mean")).round(3).to_string())
    if reps >= 10:
        d.to_csv(OUT / f"replicate_{who}.csv", index=False)
