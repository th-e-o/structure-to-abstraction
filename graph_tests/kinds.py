"""Test M of PROTOCOL_7.md: which regularities does a model state by itself? Usage: python graph_tests/kinds.py run MODEL | analyse"""
import sys

_n, sys.argv = sys.argv, sys.argv[:1]
from rules import *                                        # noqa: E402,F403

sys.argv = _n
KINDS, TX = ("hubs", "communities", "linked groups"), ("paper", "guided", "hub list", "program")


def make(kind, s, x=.1, n=64):
    if kind == "linked groups":
        return planted(x, s)[0]
    rng = np.random.default_rng([s, 71]); o = rng.permutation(n); A = np.zeros((n, n), int)
    if kind == "hubs":
        A[np.ix_(o[:8], o[8:])] = 1; A = A | A.T
    else:
        lab = np.empty(n, int); lab[o] = np.arange(n) // 16; A = (lab[:, None] == lab).astype(int); np.fill_diagonal(A, 0)
    e = np.argwhere(np.triu(A)); out = e[rng.permutation(len(e))[: round(x * len(e))]]; free = np.argwhere(np.triu(1 - A, 1)); new = free[rng.permutation(len(free))[: len(out)]]
    A[out[:, 0], out[:, 1]] = A[out[:, 1], out[:, 0]] = 0; A[new[:, 0], new[:, 1]] = A[new[:, 1], new[:, 0]] = 1
    return A


def run(who):
    R, api = client(who); rows, B = [], []
    with ThreadPoolExecutor(6) as ex:
        for j, f in [((k, s, t), ex.submit(one, R, api, "k_" + k, s, [t], make(k, s))) for s in range(30, 40) for k in KINDS for t in TX]:
            try:
                a, b = f.result(); rows += [dict(kind=j[0], **v) for v in a]; B += [dict(kind=j[0], **v) for v in b]
            except Exception as e:                           # noqa: BLE001
                print("failed", j, type(e).__name__, str(e)[:100], flush=True)
    d = pd.DataFrame(rows).drop(columns="moved"); d.to_csv(OUT / f"kinds_{who}.csv", index=False); (OUT / f"kinds_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); print(d.pivot_table(index="text", columns="kind", values="auc").round(3).to_string())


def analyse():
    res, tab = [], []
    for p in sorted(OUT.glob("kinds_*.csv")):
        who = p.stem[6:]
        if who in ("tests", "means"):
            continue
        d = pd.read_csv(p); m = d.pivot_table(index="text", columns="kind", values="auc"); tab.append(m.assign(model=who)); print(who); print(m.round(3).to_string()); print("share of the reachable:", ((m.loc["paper"] - .5) / (m.loc["program"] - .5)).round(2).to_dict())
        w = d.pivot_table(index="graph", columns=["text", "kind"], values="auc")
        for t in ("paper", "guided"):
            for a, b in (("hubs", "linked groups"), ("hubs", "communities"), ("communities", "linked groups")):
                v = (w[t, a] - w[t, b]).dropna(); res.append(dict(model=who, text=t, comparison=f"{a} - {b}", diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
            for k in KINDS:
                v = (w[t, k] - w["hub list", k]).dropna(); res.append(dict(model=who, text=t, comparison=f"{k}: minus hub list", diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    pd.concat(tab).round(5).to_csv(OUT / "kinds_means.csv"); r = pd.DataFrame(res); r.round(5).to_csv(OUT / "kinds_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    run(sys.argv[2]) if sys.argv[1] == "run" else analyse()
