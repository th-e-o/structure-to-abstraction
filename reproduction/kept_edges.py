"""Which source relations survive in one brief per prompt (4 themes, 128 nodes, repetition 0),
for the drawing on the beginner's page. Reads the label embeddings cached by rerun_tnl.py.

Usage: python reproduction/kept_edges.py      writes out_rerun/kept_edges.json
"""
import json

import rerun_tnl as R

C, S, G, REP = ("paper", "exhaustive_1000"), 4, 32, 0
g1 = R.load()[f"data/s{S}g{G}.json"]["g1"]
api = R.Api(R.HERE / "rerun_cache", 0)            # budget 0: cache only
V1 = api.embed([x.lower().strip() for x in g1["labels"]])
out = {}
for g in json.loads((R.HERE / "out_rerun/graphs.json").read_text(encoding="utf-8")):
    if g["cond"] in C and (g["s"], g["g"], g["rep"]) == (S, G, REP):
        L2, e2 = R.g2_of(g["triples"])
        b = R.assign(api.embed(L2), V1)
        got = R.edge_set([(b[u], b[v]) for u, v in e2 if b[u] >= 0 and b[v] >= 0])
        out[g["cond"]] = [[int(u), int(v)] for u, v in sorted(got & R.edge_set(g1["edges"]))]
        print(g["cond"], len(out[g["cond"]]), "of", len(R.edge_set(g1["edges"])))
(R.HERE / "out_rerun/kept_edges.json").write_text(json.dumps(out))
