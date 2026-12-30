"""Test Y of PROTOCOL_20.md. Usage: python graph_tests/whole_graph.py run DATA | analyse"""
import sys

_y, sys.argv = sys.argv, sys.argv[:1]
import more_graphs as M                                    # noqa: E402
from more_graphs import *                                  # noqa: E402,F403

sys.argv = _y


def analyse():
    d = pd.concat([pd.read_csv(OUT / "more_graphs.csv"), pd.read_csv(OUT / "whole_graph.csv")]); d["two"] = d[["alike", "between"]].mean(axis=1); d["overall"] = d[list(KIN)].mean(axis=1); res = []
    print(d[d.text.isin(["condensed first", "whole graph, random order", "whole list by hub", "list by hub", "program"])].pivot_table(index="graph", columns="text", values="two").round(3).to_string())
    for k in ("two", "overall", *KIN):
        w = d.pivot_table(index=["graph", "rep"], columns="text", values=k)
        for a, b in (("condensed first", "whole graph, random order"), ("condensed first", "whole list by hub"), ("whole list by hub", "whole graph, random order")):    # the last one added after the results
            v = (w[a] - w[b]).dropna().groupby("graph").mean(); res.append(dict(comparison=f"{a} - {b}", kind=k, first=w[a].mean(), second=w[b].mean(), diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=M.flip2(v.values)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "whole_graph_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        D = load8(sys.argv[2]); T = []
        for s in range(8):
            for g, (A, w) in D.items():
                L = names(len(A), s); E = np.random.default_rng([s, 139]).permutation(np.argwhere(np.triu(A))); T += [(g, s, "-", "whole graph, random order", "\n".join(f"{L[a]} is linked to {L[b]}." for a, b in E)), (g, s, "-", "whole list by hub", " ".join(hub(A, L)))]
        with ThreadPoolExecutor(6) as ex:
            rows = list(ex.map(lambda t: W.other("deepseek", D[t[0]][0], *t), T))
        pd.DataFrame(rows).to_csv(OUT / "whole_graph.csv", index=False)
    analyse()
