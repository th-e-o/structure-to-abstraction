"""Check added to test W (PROTOCOL_18.md). Usage: python graph_tests/other_reader_hub.py DATA"""
import sys

d_ = sys.argv[1]; sys.argv = sys.argv[:1] + ["none"]
import other_reader as W                                   # noqa: E402
from other_reader import *                                 # noqa: E402,F403

D = load(d_); T = [(g, b["rep"], w, "list by hub", cut(hub(D[g][0], names(len(D[g][0]), b["rep"])), len(b["brief"].split()))) for w in WRITERS for b in json.load(open(OUT / f"structured_{w}_texts.json")) for g in [b["graph"]] if b["text"] == "condensed first"]
T.sort(key=lambda t: WRITERS.index(t[2])); rows = []
with ThreadPoolExecutor(6) as ex:
    for t, f in [((r, *t[:3]), ex.submit(other, r, D[t[0]][0], *t)) for t in T for r in READS]:
        try:
            rows.append(f.result())
        except Exception as e:                               # noqa: BLE001
            print("failed", t, type(e).__name__, str(e)[:80], flush=True)
h = pd.DataFrame(rows); h.to_csv(OUT / "hub_other_reader.csv", index=False); a = pd.concat([pd.read_csv(OUT / "other_reader.csv"), h]); a["two"] = a[["alike", "between"]].mean(axis=1); a["overall"] = a[list(KIN)].mean(axis=1); res = []
for (r, g, w), x in a[a.writer != "-"].groupby(["reader", "graph", "writer"]):
    P = {t: y.set_index("rep")[["two", "overall", *KIN]] for t, y in x.groupby("text")}; q = (P["condensed first"] - P["list by hub"]).dropna()
    res += [dict(reader=r, graph=g, writer=w, kind=k, text=P["condensed first"][k].mean(), hub=P["list by hub"][k].mean(), diff=q[k].mean(), n=len(q), p=flip(q[k])) for k in ("two", "overall", *KIN)]
r = pd.DataFrame(res); r.round(5).to_csv(OUT / "hub_other_reader_tests.csv", index=False); print(r[r.kind.isin(["two", "overall"])].round(4).to_string())
