"""Added after test F, which gave opposite results on the news graph with the two free models: is it the writer or the reader?
Every synthesis is read by both models, with the lists of the same length; and the links it states are counted (strict definition of round 2). The syntheses of round 1 by gpt-6-luna are read as well.
Usage: python graph_tests/cross.py run | analyse"""
import sys

_x, sys.argv = sys.argv, sys.argv[:1]
from replicate import *                                    # noqa: E402,F403
from strict import Stated                                  # noqa: E402

sys.argv = _x
WHO = ("gemma", "qwen35")                                 # readers
WRITERS_ = (*WHO, "luna", "mistral", "deepseek")


def job(w, rd, r):
    f, L, V = O.features(64); R, api = client(rd); q = questions(f, 64, r); rng = np.random.default_rng([64, r, 2]); E = [tuple(map(int, e)) for e in f[["i", "j"]].values]; E = [E[i] for i in rng.permutation(len(E))]; V = [V[i] for i in rng.permutation(len(V))]
    if w == "luna":
        brief = next(b["brief"] for b in json.loads((OUT / "reader_briefs.json").read_text(encoding="utf-8")) if b["N"] == 256 and b["rep"] == r and b["words"] == 1000 and b["prompt"] == "paper" and b["writer"] == "luna")
    else:
        R0, a0 = client(w); brief = tries(R0, a0, R.BRIEF_SYS["paper"], write_prompt(R, "paper", L, f, V, E, LENGTHS[1000]), f"news_{r}", lambda x: len(str(x.get("brief", "")).split()) >= 500)["brief"]
    n = len(brief.split()); T = {"synthesis": brief, "random list": lists(L, E, n, [64, r, 1000, 3])["random list"][0]}; S = Stated(L); out = []
    for t, text in T.items():
        p = [float(v) for h in (0, 40) for v in tries(R, api, READER, read_prompt(text, q[h:h + 40], L), f"news_{r}_{t}_{h}" if w == rd else f"cross_{w}_{r}_{t}_{h}", lambda x: len(x.get("p", [])) == 40)["p"]]
        st = S.pairs(text); c = S.of; k = [bool(st[c[L[a]], c[L[b]]]) for a, b in E if c[L[a]] != c[L[b]]]; out.append(dict(writer=w, reader=rd, rep=r, text=t, words=n, auc=auc(p, [y for *_, y in q]), stated=np.mean(k)))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "run":
        rows = []
        with ThreadPoolExecutor(6) as ex:
            for u in [ex.submit(job, w, rd, r) for r in range(10) for w in WRITERS_ for rd in WHO]:
                try:
                    rows += u.result()
                except Exception as e:                       # noqa: BLE001
                    print("failed", type(e).__name__, str(e)[:120], flush=True)
        pd.DataFrame(rows).to_csv(OUT / "cross.csv", index=False)
    d = pd.read_csv(OUT / "cross.csv"); w = d.pivot_table(index=["writer", "reader", "rep"], columns="text", values=["auc", "stated"]); g = w.groupby(["writer", "reader"]).mean(); g["n"] = w.groupby(["writer", "reader"]).size()
    v = (w["auc", "synthesis"] - w["auc", "random list"]).dropna(); s = np.random.default_rng(0)
    g["diff"] = v.groupby(["writer", "reader"]).mean(); g["p"] = v.groupby(["writer", "reader"]).apply(lambda x: (1 + (abs(s.choice([-1, 1], (20000, len(x))) @ x.values) >= abs(x.sum()) - 1e-9).sum()) / 20001); g.round(5).to_csv(OUT / "cross_means.csv"); print(g.round(3).to_string())
