"""Test AD of PROTOCOL_25.md. Usage: python graph_tests/selected.py show KG ICEWS | run KG ICEWS | analyse"""
import sys

_s, sys.argv = sys.argv, sys.argv[:1]
import growing as C                                        # noqa: E402
from growing import *                                      # noqa: E402,F403
from growing import flip2                                  # noqa: E402

sys.argv = _s
NEW = ("selected", "selected, with counts")


def asked(A, s):
    f = lambda x: {v for y in x for v in f(y)} if isinstance(x, (list, tuple)) else {x}
    return {v for q in cases(A, s).values() for x, _ in q for v in f(x)}


def pick(A, s, counts):
    L = names(len(A), s); K = {L[v]: int(A[v].sum()) for v in asked(A, s)}; out = []
    for l in order("full neighbour list", A, L, s).split("\n"):
        n = l.split(" ", 1)[0]
        if n in K:
            out.append(f"{n} has {K[n]} links. It {l.split(' ', 1)[1]}" if counts else l)
    assert len(out) == len(K); return "\n".join(out)


def both(A, g, z, s):
    return [C.row(A, g, z, s, t, pick(A, s, "counts" in t)) for t in NEW]


def analyse():
    d = pd.concat([pd.read_csv(OUT / "growing.csv"), pd.read_csv(OUT / "selected.csv")]); d["overall"] = d[list(KIN)].mean(axis=1); c = ["overall", *KIN]
    print(d.groupby(["size", "text"])[["words", *c]].mean().round(3).to_string()); res = []
    for k in c:
        w = d.pivot_table(index=["graph", "size"], columns="text", values=k)
        for a, b in (("selected", "neighbours"), ("selected", "summary"), ("selected, with counts", "selected")):
            q = (w[a] - w[b]).unstack("size")
            for n, v in [(str(z), q[z]) for z in SIZES] + [("3200 minus 200", q[3200] - q[200])]:
                v = v.dropna(); res.append(dict(kind=k, comparison=f"{a} - {b}", size=n, diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=flip2(v.values)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "selected_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "analyse":
        analyse(); sys.exit()
    D = growing(*sys.argv[2:4])
    if sys.argv[1] == "show":
        for g in ("freebase0", "events0", "wordnet0"):
            for z in (200, 3200):
                print(g, z, "nodes", len(D[g][z]), "asked", len(asked(D[g][z], 0)), "words", len(pick(D[g][z], 0, False).split()))
        print(pick(D["events0"][200], 0, True)[:300])
    else:
        rows = []
        with ThreadPoolExecutor(6) as ex:
            for j, f in [((g, z, s), ex.submit(both, D[g][z], g, z, s)) for s in range(REPS) for g in D for z in SIZES]:
                try:
                    rows += f.result()
                except Exception as e:                       # noqa: BLE001
                    print("failed", j, type(e).__name__, str(e)[:120], flush=True)
        pd.DataFrame(rows).to_csv(OUT / "selected.csv", index=False); analyse()
