"""Test T of PROTOCOL_14.md. Usage: python graph_tests/paper_invented.py show | run WRITER | analyse"""
import re
import sys

_p, sys.argv = sys.argv, sys.argv[:1]
from replicate import *                                    # noqa: E402,F403
from maths import invented                                 # noqa: E402

sys.argv = _p
TEXTS = ("synthesis", "random list", "grouped list")


def labels(L, r):
    """Invented labels with as many words as the real ones."""
    ks = list(L) if isinstance(L, dict) else list(range(len(L))); n = sum(len(L[k].split()) for k in ks); w = list(invented(list(range(n))).values()); z = iter([w[i] for i in np.random.default_rng([r, 117]).permutation(n)])
    return {k: " ".join(next(z) for _ in L[k].split()) for k in ks}


def material(r):
    f, L, V = O.features(64); q = questions(f, 64, r); rng = np.random.default_rng([64, r, 2]); E = [tuple(map(int, e)) for e in f[["i", "j"]].values]
    E = [E[i] for i in rng.permutation(len(E))]; return f, labels(L, r), [V[i] for i in rng.permutation(len(V))], E, q


def prompt(R, f, L, V, E):
    p = write_prompt(R, "paper", L, f, V, E, LENGTHS[1000]); a = ", ".join(R.THEME); assert a in p
    return p.replace(a, "four invented fields", 1)


def reading(text, q, L):
    p = read_prompt(text, q, L)
    for a in ("A knowledge graph about current affairs (energy, war, trade rivalry, currencies) was described", "A knowledge graph about current affairs (energy, war, trade rivalry, currencies) was built from news headlines."):
        p = p.replace(a, "A knowledge graph about things with invented names was described" if "described" in a else "A knowledge graph links things with invented names.")
    return p


def together(text, L, E):
    s = [x.lower() for x in re.split(r"(?<=[.!?;])\s+", text)]
    return np.mean([any(L[a] in x and L[b] in x for x in s) for a, b in E])


def score(who, r, t, text, q, L):
    R, _ = client("qwen35"); p = [float(v) for h in (0, 40) for v in tries(R, client("qwen35")[1], READER, reading(text, q[h:h + 40], L), f"pinv_{who}_{r}_{t}_{h}", lambda x: len(x.get("p", [])) == 40)["p"]]
    return auc(p, [y for *_, y in q])


def job(who, r):
    f, L, V, E, q = material(r); R, api = client(who); brief = tries(R, api, R.BRIEF_SYS["paper"], prompt(R, f, L, V, E), f"pinv_{r}", lambda x: len(str(x.get("brief", "")).split()) >= 500)["brief"]
    T = {"synthesis": brief, **{k: v[0] for k, v in lists(L, E, len(brief.split()), [64, r, 1000, 3]).items()}}
    if who == "qwen35":
        T["no text"] = ""
    return [dict(writer=who if t != "no text" else "-", rep=r, text=t, words=len(x.split()), stated=together(x, L, E), auc=score(who, r, t, x, q, L)) for t, x in T.items()], dict(writer=who, rep=r, brief=brief)


def analyse():
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("paperinv_*.csv")) if p.stem[9:] not in ("means", "tests")]); m = d.groupby(["writer", "text"]).agg(n=("auc", "size"), auc=("auc", "mean"), stated=("stated", "mean"), words=("words", "mean")); m.round(5).to_csv(OUT / "paperinv_means.csv"); print(m.round(3).to_string())
    c = pd.read_csv(OUT / "cross.csv").query("reader == 'qwen35'"); none = d[d.text == "no text"].set_index("rep").auc; res = []; add = lambda w, n, v: res.append(dict(writer=w, comparison=n, diff=v.dropna().mean(), sd=v.std(), n=v.notna().sum(), p=flip(v)))
    for w, x in d[d.writer != "-"].groupby("writer"):
        y = x.pivot(index="rep", columns="text", values="auc"); add(w, "synthesis - no text", y.synthesis - none); add(w, "synthesis - grouped list", y.synthesis - y["grouped list"]); add(w, "synthesis - random list", y.synthesis - y["random list"])
        z = c[c.writer == w].pivot(index="rep", columns="text", values="auc")
        for t in TEXTS:
            if t in z:
                add(w, f"{t}: invented - real names", y[t] - z[t])
        if "random list" in z:
            add(w, "names: loss of synthesis - loss of random list", (y.synthesis - z.synthesis) - (y["random list"] - z["random list"]))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "paperinv_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        f, L, V, E, q = material(0); R, _ = client("qwen35"); p = prompt(R, f, L, V, E); print(len(E), len(set(L.values())) == len(L)); print(p[:900], "\n...\n", p[-300:]); print(reading("X", q[:3], L)); print(reading("", q[:1], L)[:200])
        T = lists(L, E, 950, [64, 0, 1000, 3]); L0 = O.features(64)[1]; T0 = lists(L0, E, 950, [64, 0, 1000, 3]); print({k: (len(v[1]), len(T0[k][1])) for k, v in T.items()}); print({k: round(together(v[0], L, E), 2) for k, v in T.items()})
    elif sys.argv[1] == "run":
        who = sys.argv[2]; rows, B = [], []
        with ThreadPoolExecutor(5) as ex:
            for u in [ex.submit(job, who, r) for r in range(10)]:
                try:
                    a, b = u.result(); rows += a; B.append(b)
                except Exception as e:                       # noqa: BLE001
                    print("failed", type(e).__name__, str(e)[:120], flush=True)
        pd.DataFrame(rows).to_csv(OUT / f"paperinv_{who}.csv", index=False); (OUT / f"paperinv_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
    else:
        analyse()
