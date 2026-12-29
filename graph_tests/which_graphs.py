"""Test I of PROTOCOL_4.md: does the graph decide whether condensing helps? Usage: python graph_tests/which_graphs.py run MODEL DATA_DIR | analyse"""
import sys

_w, sys.argv = sys.argv, sys.argv[:1]
from rules import *                                        # noqa: E402,F403
from condense import graphs, planted                       # noqa: E402

sys.argv = _w
USE = ["hub list", "program", "paper", "condensed first"]


def chosen(data):
    d = pd.read_csv(OUT / "condense.csv"); d = d[(d.control == 0) & d.relations.between(100, 700) & (d.nodes <= 256) & ~d.graph.str.startswith("planted")]; keep = set(zip(d.graph, d["sample"]))
    return [(f"{n} #{s}", A) for n, s, A in graphs(data) if (n, s) in keep and ("one relation" in n or s == 0)] + [(f"planted, {round(100 * x)} % moved #0", planted(x, 0)[0]) for x in (.1, .4)]


def run(who, data):
    R, api = client(who); G = chosen(data); rows = []; print(len(G), "graphs", flush=True)
    with ThreadPoolExecutor(6) as ex:
        for j, f in [((n, s, t), ex.submit(one, R, api, "g_" + n, 500 + s, [t], A)) for s in range(5) for n, A in G for t in USE]:
            try:
                rows += f.result()[0]
            except Exception as e:                           # noqa: BLE001
                print("failed", j, type(e).__name__, str(e)[:100], flush=True)
    d = pd.DataFrame(rows).rename(columns={"moved": "graph", "graph": "shuffle"}); d["graph"] = d.graph.str[2:]; d.to_csv(OUT / f"which_{who}.csv", index=False); print(d.pivot_table(index="graph", columns="text", values="auc").round(3).to_string())


def analyse():
    from scipy.stats import spearmanr
    c = pd.read_csv(OUT / "condense.csv"); c["key"] = c.graph + " #" + c["sample"].astype(str); o = c[c.control == 0].set_index("key"); z = c[c.control > 0].groupby("key").saving.mean(); res = []
    for p in sorted(OUT.glob("which_*.csv")):
        who = p.stem[6:]
        if who.startswith("summary"):
            continue
        w = pd.read_csv(p).pivot_table(index="graph", columns="text", values="auc"); w["excess saving"] = o.saving.reindex(w.index) - z.reindex(w.index); w["relations"] = o.relations.reindex(w.index)
        w["program - hub list"] = w.program - w["hub list"]; w["condensed first - paper"] = w["condensed first"] - w.paper; w["model"] = who; res.append(w.reset_index()); print(who); print(w.sort_values("excess saving").drop(columns="model").round(3).to_string())
        for k in ("program - hub list", "condensed first - paper"):
            x = w.dropna(subset=[k, "excess saving"]); print(k, "rank correlation %.2f, p = %.4f, n = %d" % (*spearmanr(x["excess saving"], x[k]), len(x)))
    pd.concat(res).round(5).to_csv(OUT / "which_summary.csv", index=False)


if __name__ == "__main__":
    run(sys.argv[2], sys.argv[3]) if sys.argv[1] == "run" else analyse()
