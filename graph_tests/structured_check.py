"""Test V2 of PROTOCOL_17.md. Usage: python graph_tests/structured_check.py run DATA WRITER... | analyse"""
import sys

_k, sys.argv = sys.argv, sys.argv[:1]
from structured import *                                   # noqa: E402,F403

sys.argv = _k


def check(who, s, A, n):
    L = names(len(A), s); E = [tuple(map(int, e)) for e in np.argwhere(np.triu(A))]; t = lists(L, E, n, [s, 137])["grouped list"][0]
    return dict(writer=who, graph="freebase", rep=s, text="grouped list", words=len(t.split()), **read_(f"strg_{who}_{s}", t, cases(A, s), L))


def analyse():
    g = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("grouped_structured_*.csv"))]); d = pd.concat([g] + [pd.read_csv(p) for p in sorted(OUT.glob("structured_*.csv")) if p.stem[11:] not in ("means", "tests")]).query("graph == 'freebase'").copy()
    d["overall"] = d[list(KIN)].mean(axis=1); d["two"] = d[["alike", "between"]].mean(axis=1); c = [*KIN, "overall", "two"]; d["order"] = d.writer; prog = d[d.text == "program"].set_index("rep")[c]; res = []
    print(d[d.text.isin(["grouped list", "condensed first", "paper", "program", "no text", "list as long as condensed first"])].groupby(["writer", "text"])[["words", *c]].mean().round(3).to_string())
    for w, x in d[d.writer.isin(g.writer.unique())].groupby("writer"):
        P = {t: y.set_index("rep")[c] for t, y in x.groupby("text")}
        for n, a, b in (("condensed first - grouped list", P["condensed first"], P["grouped list"]), ("paper - grouped list", P["paper"], P["grouped list"]), ("condensed first - list by hub", P["condensed first"], P["list as long as condensed first"]), ("condensed first - program", P["condensed first"], prog)):
            q = (a - b).dropna(); res += [dict(writer=w, comparison=n, kind=k, diff=q[k].mean(), sd=q[k].std(), n=len(q), p=flip(q[k])) for k in ("two", "overall", *KIN)]
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "grouped_tests.csv", index=False); print(r[r.kind.isin(["two", "overall"])].round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        A = load(sys.argv[2])["freebase"][0]
        for who in sys.argv[3:]:
            n = pd.read_csv(OUT / f"structured_{who}.csv").query("graph == 'freebase' and text == 'condensed first'").set_index("rep").words; rows = []
            with ThreadPoolExecutor(5) as ex:
                for s, f in [(s, ex.submit(check, who, s, A, int(k))) for s, k in n.items()]:
                    try:
                        rows.append(f.result())
                    except Exception as e:                   # noqa: BLE001
                        print("failed", who, s, type(e).__name__, str(e)[:100], flush=True)
            pd.DataFrame(rows).to_csv(OUT / f"grouped_structured_{who}.csv", index=False)
    else:
        analyse()
