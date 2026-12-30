"""Test W of PROTOCOL_18.md. Usage: python graph_tests/other_reader.py run DATA | analyse"""
import sys

_o, sys.argv = sys.argv, sys.argv[:1]
from structured_check import *                             # noqa: E402,F403

sys.argv = _o


def texts(A):
    for w in ("qwen35", "deepseek"):
        for b in json.load(open(OUT / f"structured_{w}_texts.json")):
            if b["graph"] == "freebase" and b["text"] == "condensed first":
                s = b["rep"]; L = names(len(A), s); E = [tuple(map(int, e)) for e in np.argwhere(np.triu(A))]
                yield s, w, "condensed first", b["brief"]; yield s, w, "grouped list", lists(L, E, len(b["brief"].split()), [s, 137])["grouped list"][0]
                if w == "qwen35":
                    yield s, "-", "program", cut(program(A, L), 600)


def other(A, s, w, t, x):
    Q, L = cases(A, s), names(len(A), s); R, api = client("deepseek")
    y = tries(R, api, "You answer questions about a graph you cannot see. Return strict JSON only.", question(x, Q, L), f"oth_{w}_{s}_{t}", lambda x: all(isinstance(x.get(c), list) and len(x[c]) == len(Q[k]) for c, k in zip("abc", KIN)))
    return dict(writer=w, rep=s, text=t, words=len(x.split()), **{k: auc([float(v) for v in y[c]], [z for _, z in Q[k]]) for c, k in zip("abc", KIN)})


def analyse():
    d = pd.read_csv(OUT / "other_reader.csv"); d["two"] = d[["alike", "between"]].mean(axis=1); d["overall"] = d[list(KIN)].mean(axis=1); c = ["two", "overall", *KIN]; print(d.groupby(["writer", "text"])[c].agg("mean").round(3).join(d.groupby(["writer", "text"]).size().rename("n")).to_string())
    P = {k: x.set_index("rep")[c] for k, x in d.groupby(["writer", "text"])}; res = []
    for n, a, b in (("qwen4 text - grouped list", ("qwen35", "condensed first"), ("qwen35", "grouped list")), ("deepseek text - grouped list", ("deepseek", "condensed first"), ("deepseek", "grouped list")), ("qwen4 text - program", ("qwen35", "condensed first"), ("-", "program"))):
        q = (P[a] - P[b]).dropna(); res += [dict(comparison=n, kind=k, diff=q[k].mean(), sd=q[k].std(), n=len(q), p=flip(q[k])) for k in c]
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "other_reader_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        A = load(sys.argv[2])["freebase"][0]; T = sorted(texts(A), key=lambda t: t[0]); print(len(T), "texts", flush=True); rows = []
        with ThreadPoolExecutor(5) as ex:
            for t, f in [(t, ex.submit(other, A, *t)) for t in T]:
                try:
                    rows.append(f.result())
                except Exception as e:                       # noqa: BLE001
                    print("failed", t[:3], type(e).__name__, str(e)[:100], flush=True)
        pd.DataFrame(rows).to_csv(OUT / "other_reader.csv", index=False)
    analyse()
