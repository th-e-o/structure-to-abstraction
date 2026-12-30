"""Test AB of PROTOCOL_23.md. Usage: python graph_tests/layout_paper.py show | run WRITER | analyse"""
import sys

_h, sys.argv = sys.argv, sys.argv[:1]
from replicate import *                                    # noqa: E402,F403
from api import FreeApi                                    # noqa: E402
from strict import Stated                                  # noqa: E402

sys.argv = _h


def prompt(R, g, r, lay):
    f, L, V = O.features(g); rng = np.random.default_rng([g, r, 151]); E = [tuple(map(int, e)) for e in f[["i", "j"]].values]; E = [E[i] for i in rng.permutation(len(E))]; V = [V[i] for i in rng.permutation(len(V))]
    p = write_prompt(R, "paper", L, f, V, E, LENGTHS[1000])
    if lay == "neighbours":
        old = "\n".join(f"{L[a]} --influences--> {L[b]}" for a, b in E); assert old in p; X = []
        for v in V:
            o, i = [L[b] for a, b in E if a == v], [L[a] for a, b in E if b == v]; X.append(L[v] + (f" --influences--> {', '.join(o)}" if o else "") + (";" if o and i else "") + (f" <--is influenced by-- {', '.join(i)}" if i else ""))
        p = p.replace(old, "\n".join(X), 1)
    return p, L, E


def job(who, g, r, lay):
    R, _ = client("gemma"); api = FreeApi("deepseek" if who == "fast" else who)
    if who == "fast":
        api.extra = dict(reasoning_effort="none")
    p, L, E = prompt(R, g, r, lay); b = tries(R, api, R.BRIEF_SYS["paper"], p, f"layp_{who}_{g}_{r}_{lay}", lambda x: len(str(x.get("brief", "")).split()) >= 500)["brief"]
    S = Stated(L); M = np.triu(S.pairs(b), 1); T = {tuple(sorted((S.of[L[i]], S.of[L[j]]))) for i, j in E}; T = {t for t in T if t[0] != t[1]}; n = sum(M[t] for t in T)
    return dict(writer=who, nodes=4 * g, rep=r, layout=lay, words=len(b.split()), relations=len(T), stated=n / len(T), number=int(n), precision=n / M.sum() if M.sum() else np.nan), dict(writer=who, nodes=4 * g, rep=r, layout=lay, brief=b)


def analyse():
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("paperlay_*.csv")) if "tests" not in p.stem]); c = ["stated", "number", "precision", "words"]; print(d.groupby(["writer", "nodes", "layout"])[c].mean().round(3).to_string()); res = []
    for (w, n), x in d.groupby(["writer", "nodes"]):
        for k in c:
            q = x.pivot(index="rep", columns="layout", values=k); v = (q["neighbours"] - q["one per line"]).dropna(); res.append(dict(writer=w, nodes=n, kind=k, diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    for w, x in d.groupby("writer"):
        q = x.pivot_table(index=["nodes", "rep"], columns="layout", values="stated"); v = (q["neighbours"] - q["one per line"]).unstack("nodes"); v = (v[256] - v[64]).dropna(); res.append(dict(writer=w, nodes="256 - 64", kind="stated", diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "paperlay_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        R, _ = client("gemma")
        for l in ("one per line", "neighbours"):
            p, L, E = prompt(R, 8, 0, l); print(p[:200], "...", p[p.index("EDGES:\n"):][:700], "\n")
    elif sys.argv[1] == "run":
        who = sys.argv[2]; rows, B = [], []
        with ThreadPoolExecutor(5) as ex:
            for j, f in [((g, r, l), ex.submit(job, who, g, r, l)) for r in range(10) for g in (64, 32, 16, 8) for l in ("one per line", "neighbours")]:
                try:
                    a, b = f.result(); rows.append(a); B.append(b)
                except Exception as e:                       # noqa: BLE001
                    print("failed", j, type(e).__name__, str(e)[:100], flush=True)
        pd.DataFrame(rows).to_csv(OUT / f"paperlay_{who}.csv", index=False); (OUT / f"paperlay_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
    else:
        analyse()
