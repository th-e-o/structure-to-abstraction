"""Test W of PROTOCOL_18.md. Usage: python graph_tests/other_reader.py run DATA | analyse   (readers without reasoning)"""
import sys

_o, sys.argv = sys.argv, sys.argv[:1]
from structured_check import *                             # noqa: E402,F403
from api import FreeApi                                    # noqa: E402

sys.argv = _o


SYS, READS = "You answer questions about a graph you cannot see. Return strict JSON only.", dict(deepseek=3, gemma=1)


def texts(D):
    B = {(w, b["graph"], b["rep"], b["text"]): b["brief"] for w in WRITERS for b in json.load(open(OUT / f"structured_{w}_texts.json"))}
    for g, (A, w) in D.items():
        for s in range(20):
            L = names(len(A), s); E = [tuple(map(int, e)) for e in np.argwhere(np.triu(A))]; yield g, s, "-", "no text", ""; yield g, s, "-", "program", cut(program(A, L), w)
            for k in WRITERS:
                for t in WRITTEN:
                    if (k, g, s, t) in B:
                        b = B[k, g, s, t]; yield g, s, k, t, b; yield g, s, k, f"grouped list for {t}", lists(L, E, len(b.split()), [s, 137])["grouped list"][0]


WRITERS = ("qwen35", "deepseek", "mistral", "gemma")


def other(reader, A, g, s, w, t, x):
    Q, L = cases(A, s), names(len(A), s); R, _ = client("gemma"); api = FreeApi(reader); api.max_out = 2000
    if reader == "deepseek":
        api.extra = dict(reasoning_effort="none")
    ok = lambda x: all(isinstance(x.get(c), list) and len(x[c]) == len(Q[k]) for c, k in zip("abc", KIN)); Y = [tries(R, api, SYS, question(x, Q, L), f"oth2_{g}_{w}_{s}_{t}_{i}", ok) for i in range(READS[reader])]
    return dict(reader=reader, graph=g, writer=w, rep=s, text=t, words=len(x.split()), **{k: auc(np.mean([[float(v) for v in y[c]] for y in Y], axis=0), [z for _, z in Q[k]]) for c, k in zip("abc", KIN)})


def analyse():
    d = pd.read_csv(OUT / "other_reader.csv"); d["two"] = d[["alike", "between"]].mean(axis=1); d["overall"] = d[list(KIN)].mean(axis=1); c = ["two", "overall", *KIN]; m = d.groupby(["reader", "graph", "writer", "text"])[c].mean().join(d.groupby(["reader", "graph", "writer", "text"]).size().rename("n")); m.round(5).to_csv(OUT / "other_reader_means.csv"); print(m.round(3).to_string()); res = []
    for (r, g), y in d.groupby(["reader", "graph"]):
        P = {k: x.set_index("rep")[c] for k, x in y.groupby(["writer", "text"])}
        for w in WRITERS:
            for n, a, b in ((f"{t} - {n}", (w, t), b) for t in WRITTEN for n, b in (("grouped list", (w, f"grouped list for {t}")), ("program", ("-", "program")), ("no text", ("-", "no text")))):
                q = (P[a] - P[b]).dropna(); res += [dict(reader=r, graph=g, writer=w, comparison=n, kind=k, diff=q[k].mean(), sd=q[k].std(), n=len(q), p=flip(q[k])) for k in c]
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "other_reader_tests.csv", index=False); print(r[r.kind.isin(["two"])].round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        D = load(sys.argv[2]); T = sorted(texts(D), key=lambda t: t[1]); print(len(T), "texts", flush=True); rows = []
        with ThreadPoolExecutor(6) as ex:
            for t, f in [((r, *t[:4]), ex.submit(other, r, D[t[0]][0], *t)) for t in T for r in READS]:
                try:
                    rows.append(f.result())
                except Exception as e:                       # noqa: BLE001
                    print("failed", t, type(e).__name__, str(e)[:100], flush=True)
        pd.DataFrame(rows).to_csv(OUT / "other_reader.csv", index=False)
    analyse()
