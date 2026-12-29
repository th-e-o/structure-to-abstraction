"""Study 1 of PROTOCOL.md: is the arrow of each relation kept? No API call. Usage: python graph_tests/direction.py"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "exploration"), str(HERE.parent / "reproduction")]
import order_test as T                                     # noqa: E402

OUT = HERE / "out"
P = T.R.load()
norm = lambda x: re.sub(r"^the ", "", re.sub(r"[^a-z0-9 ]+", " ", str(x).lower().replace("u.s.", "us")).strip()).replace("  ", " ")
DIRECTED = re.compile(r"influenc|affect|feed|shape|drive|lead(s)? to")
SYMMETRIC = re.compile(r"link|connect|associat|tied|edge|relat")


def source(s, g, dedupe):
    """Relations in the direction written in the prompt."""
    G = P[f"data/s{s}g{g}.json"]["g1"]
    if dedupe:
        L, _, E, _ = T.graph(P, g)
    else:                                    # rerun_tnl.py wrote the edges as stored
        L, E = G["labels"], G["edges"]
    return {(norm(L[e[0]]), norm(L[e[1]])) for e in E if norm(L[e[0]]) != norm(L[e[1]])}


def classify(E, triples):
    """Relation -> list of (kind, triple); kind is same, reversed, symmetric or other."""
    hit = {}
    for t in triples:
        if not isinstance(t, dict):
            continue
        a, b, r = norm(t.get("s", "")), norm(t.get("o", "")), str(t.get("r", "")).lower()
        e = (a, b) if (a, b) in E else (b, a) if (b, a) in E else None
        if e is None:
            continue
        passive = bool(re.search(r"\bby\b", r)) and bool(DIRECTED.search(r))
        if DIRECTED.search(r):
            k = "same" if (e == (a, b)) != passive else "reversed"
        else:
            k = "symmetric" if SYMMETRIC.search(r) else "other"
        hit.setdefault(e, []).append((k, t))
    return hit


def verdict(ks):
    ks = set(ks)
    if {"same", "reversed"} <= ks:
        return "both"
    for k, v in (("same", "same"), ("reversed", "reversed"), ("symmetric", "unstated")):
        if k in ks:
            return v
    return "unclassified"


def main():
    rows, rev = [], []
    def add(run, N, i, E, triples, brief):
        h = classify(E, triples)
        c = pd.Series([verdict([k for k, _ in v]) for v in h.values()], dtype=object).value_counts()
        rows.append(dict(run=run, N=N, brief=i, source=len(E), found=len(h), **{k: int(c.get(k, 0)) for k in ("same", "reversed", "both", "unstated", "unclassified")}))
        for e, v in h.items():
            if verdict([k for k, _ in v]) == "reversed":
                rev.append(dict(run=run, N=N, brief=i, prompt=" -> ".join(e), triple=json.dumps(v[0][1])))
    for pre, name in (("order_", "terra, order test"), ("order_luna_", "luna, order test")):
        for i, b in enumerate(json.loads((T.HERE / "out" / f"{pre}briefs.json").read_text(encoding="utf-8"))):
            if b["ok"]:
                add(name, b["N"], i, source(4, b["N"] // 4, True), b["triples"], b["brief"])
    for i, b in enumerate(json.loads((HERE.parent / "reproduction/out_rerun/graphs.json").read_text(encoding="utf-8"))):
        if b["s"] == 4:
            add("terra, " + b["cond"], 4 * b["g"], i, source(4, b["g"], False), b["triples"], b["brief"])
    d = pd.DataFrame(rows); d.to_csv(OUT / "direction_briefs.csv", index=False)
    pd.DataFrame(rev).to_csv(OUT / "direction_reversed.csv", index=False)
    rng = np.random.default_rng(0); res = []
    for (run, N), x in d.groupby(["run", "N"]):
        f = lambda y: (y.unstated.sum() / max(1, y.found.sum()), (y.reversed.sum() + y.both.sum()) / max(1, (y.same + y.reversed + y.both).sum()), y.same.sum() / y.source.sum())
        B = np.array([f(x.iloc[rng.integers(0, len(x), len(x))]) for _ in range(2000)]) if len(x) > 1 else np.full((1, 3), np.nan)
        lo, hi = np.nanpercentile(B, [2.5, 97.5], axis=0) if len(x) > 1 else (np.full(3, np.nan),) * 2
        u, r, k = f(x)
        res.append(dict(run=run, N=N, briefs=len(x), found=x.found.sum() / x.source.sum(), unstated=u, unstated_lo=lo[0], unstated_hi=hi[0],
                        reversed=r, reversed_lo=lo[1], reversed_hi=hi[1], unclassified=x.unclassified.sum() / x.found.sum(), found_with_arrow=k))
    r = pd.DataFrame(res); r.round(4).to_csv(OUT / "direction_summary.csv", index=False)
    print(r.round(3).to_string())


if __name__ == "__main__":
    main()
