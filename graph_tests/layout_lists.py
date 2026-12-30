"""Last comparison of PROTOCOL_22.md. Usage: python graph_tests/layout_lists.py KG"""
import sys

d_ = sys.argv[1]; sys.argv = sys.argv[:1] + ["none"]
from sorting import *                                      # noqa: E402,F403
from sorting import W                                      # noqa: E402

D = load8(d_); T = []
for b in json.load(open(OUT / "again_layout_texts.json")):
    if b["text"] == "neighbours":
        g, s = b["graph"], b["rep"]; A = D[g][0]; L = names(len(A), s); n = len(b["brief"].split())
        T += [(g, s, "laylist", "grouped list", lists(L, [tuple(map(int, e)) for e in np.argwhere(np.triu(A))], n, [s, 137])["grouped list"][0]), (g, s, "laylist", "list by hub", cut(hub(A, L), n))]
with ThreadPoolExecutor(6) as ex:
    r = pd.DataFrame(ex.map(lambda t: W.other("deepseek", D[t[0]][0], *t), T))
r.to_csv(OUT / "layout_lists.csv", index=False); d = pd.concat([pd.read_csv(OUT / "again_layout.csv"), r]); d["two"] = d[["alike", "between"]].mean(axis=1); d["overall"] = d[list(KIN)].mean(axis=1); c = ["overall", "two", *KIN]
print(d.groupby("text")[[*c, "words"]].mean().round(3).to_string()); print(d.pivot_table(index="graph", columns="text", values="overall").round(2).to_string()); res = []
for k in c:
    w = d.pivot_table(index=["graph", "rep"], columns="text", values=k)
    for a in ("neighbours", "one per line"):
        for b in ("grouped list", "list by hub"):
            v = (w[a] - w[b]).dropna().groupby("graph").mean(); res.append(dict(comparison=f"summary from {a} - {b}", kind=k, diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=flip2(v.values)))
r = pd.DataFrame(res); r.round(5).to_csv(OUT / "layout_lists_tests.csv", index=False); print(r.round(4).to_string())
