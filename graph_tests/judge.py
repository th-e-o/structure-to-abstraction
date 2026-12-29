"""Test A of PROTOCOL_paid.md: controls for the judge of Table 1.
`words` was added after the first results: relations written in the brief's own wording against random pairs of the same wordings.
Usage: python graph_tests/judge.py run luna 3 | run terra 1 | words luna 3 | words terra 1 | analyse"""
import ast
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "exploration")]
import explore as X                                        # noqa: E402
from api import client                                     # noqa: E402

OUT = HERE / "out"
SRC = (HERE.parent / "experiments/judge_table1.py").read_text(encoding="utf-8")
SYS = ast.literal_eval(SRC[SRC.index("JUDGE_SYS = (") + 12:SRC.index("\n\n\ndef judge_cell")])
LABELS = ["direct", "path-supported", "abstractive", "unsupported"]


def prompt(nodes, edges, rels):
    """Same text as judge_table1.py."""
    a = SRC.index("    user = (") + 11; b = SRC.index("    tag = f\"judge_")
    return eval(SRC[a:b].strip(), {"nodes": nodes, "edges": edges, "rels": rels})


def batches(n_batches):
    G0 = X.P["data/g0.json"]["labels"]
    for s, g in X.CELLS:
        if s * g < 16:
            continue
        c = X.cell(s, g); L = c["g1"]["labels"]; E = X.eset(c["g1"]["edges"]); G = nx.Graph(); G.add_nodes_from(range(len(L))); G.add_edges_from(E)
        D = dict(nx.all_pairs_shortest_path_length(G)); by = {}
        for a in range(len(L)):
            for b in range(a + 1, len(L)):
                by.setdefault(D[a].get(b, 99), []).append((a, b))
        away = [G0[i] for i, m in enumerate(X.assign(c["m_g0_g1"]["ab"])) if m < 0]
        nodes = ", ".join(sorted(L)); edges = "; ".join(f"{L[u]} — {L[v]}" for u, v in sorted(E))
        for r in c["reps"]:
            back = X.assign(r["m_g1_g2s"]["ba"]); seen, real = set(), []
            for a, b, *_ in r["g2s"]["edges"]:
                p = tuple(sorted((back[a], back[b])))
                if p[0] >= 0 and p[0] != p[1] and p not in E and p not in seen:
                    seen.add(p); real.append((r["g2s"]["labels"][a], r["g2s"]["labels"][b], *(int(q) for q in p)))
            for n in range(n_batches):
                rng = np.random.default_rng([s, g, r["rep"], n]); it = []
                pick = [real[i] for i in rng.permutation(len(real))[:2]]
                for x, y, a, b in pick:
                    d = D[a].get(b, 99); free = [p for p in by[d] if p not in seen] or by[d]
                    u, v = free[rng.integers(len(free))]
                    it += [("real", d, x, y), ("real, source names", d, L[a], L[b]), ("control", d, L[u], L[v])]
                es = sorted(E)
                for _ in range(2):
                    u, v = es[rng.integers(len(es))]; it.append(("edge", 1, L[u], L[v]))
                    it.append(("foreign", -1, L[rng.integers(len(L))], away[rng.integers(len(away))]))
                it = [it[i] for i in rng.permutation(len(it))]
                yield dict(s=s, g=g, N=s * g, rep=r["rep"], batch=n), it, prompt(nodes, edges, "\n".join(f"{i+1}. {x}  —  {y}" for i, (_, _, x, y) in enumerate(it)))


def word_batches(n_batches):
    """Three relations of the brief and, for each, two of its entities that the brief does not link, mapped to source nodes at the
    same distance. Both in the brief's wording."""
    for s, g in X.CELLS:
        if s * g < 16:
            continue
        c = X.cell(s, g); L = c["g1"]["labels"]; E = X.eset(c["g1"]["edges"]); G = nx.Graph(); G.add_nodes_from(range(len(L))); G.add_edges_from(E)
        D = dict(nx.all_pairs_shortest_path_length(G)); nodes = ", ".join(sorted(L)); edges = "; ".join(f"{L[u]} — {L[v]}" for u, v in sorted(E))
        for r in c["reps"]:
            back = X.assign(r["m_g1_g2s"]["ba"]); W = r["g2s"]["labels"]; linked = X.eset(r["g2s"]["edges"]); by = {}
            dist = lambda a, b: D[int(back[a])].get(int(back[b]), 99)
            ok = [i for i in range(len(W)) if back[i] >= 0]
            for a in ok:
                for b in ok:
                    if a < b and back[a] != back[b] and tuple(sorted((back[a], back[b]))) not in E:
                        by.setdefault(((a, b) in linked, dist(a, b)), []).append((a, b))
            real = [(d, p) for (k, d), v in by.items() if k for p in v]
            for n in range(n_batches):
                rng = np.random.default_rng([s, g, r["rep"], n, 9]); it = []
                for i in rng.permutation(len(real))[:3]:
                    d, (a, b) = real[i]; free = by.get((False, d), [])
                    if free:
                        u, v = free[rng.integers(len(free))]; it += [("real", d, W[a], W[b]), ("control, brief wording", d, W[u], W[v])]
                if it:
                    it = [it[i] for i in rng.permutation(len(it))]
                    yield dict(s=s, g=g, N=s * g, rep=r["rep"], batch=n), it, prompt(nodes, edges, "\n".join(f"{i+1}. {x}  —  {y}" for i, (_, _, x, y) in enumerate(it)))


def run(short, n, make=batches, name="judge"):
    M, api = client(short); rows = []; js = list(make(n))
    def one(j):
        k, it, p = j
        return M.parse(api.chat(SYS, p, f"{name}_{k}")).get("labels", [])
    with ThreadPoolExecutor(16) as ex:
        for (k, it, _), f in [(j, ex.submit(one, j)) for j in js]:
            try:
                lab = f.result()
            except Exception as e:
                print("failed", k, type(e).__name__, str(e)[:120]); continue
            if len(lab) != len(it):
                print("bad length", k); continue
            rows += [dict(judge=short, **k, type=t, distance=d, subj=x, obj=y, label=l) for (t, d, x, y), l in zip(it, lab)]
    pd.DataFrame(rows).to_csv(OUT / f"{name}_{short}.csv", index=False)
    print(short, len(js), "batches", len(rows), "items", f"${api.spent:.3f}")


def analyse():
    d = pd.concat([pd.read_csv(OUT / f"judge_{m}.csv") for m in ("luna", "terra")]); rng = np.random.default_rng(0)
    d["size"] = np.where(d.N <= 16, "16", np.where(d.N <= 96, "24-96", "128-256"))
    t = d.groupby(["judge", "size", "type"]).label.value_counts(normalize=True).unstack(fill_value=0)[LABELS]
    t["n"] = d.groupby(["judge", "size", "type"]).size(); t.round(4).to_csv(OUT / "judge_shares.csv"); print(t.round(2).to_string())
    d["distance_band"] = np.where(d.distance == 2, "2", np.where(d.distance == 3, "3", np.where(d.distance > 3, "4+", "-")))
    q = d[d.type.str.startswith(("real", "control"))].groupby(["judge", "distance_band", "type"]).label.value_counts(normalize=True).unstack(fill_value=0)[LABELS]
    q["n"] = d.groupby(["judge", "distance_band", "type"]).size(); q.round(4).to_csv(OUT / "judge_by_distance.csv"); print(q.round(2).to_string())
    res = []
    for m in ("luna", "terra"):
        for band, x in list(d[d.judge == m].groupby("size")) + [("all", d[d.judge == m])]:
            for lab in LABELS:
                # two stages: graphs, then briefs within each graph; differences of pooled shares
                A = {k: {r: [(z.type.eq(t) & z.label.eq(lab)).sum() for t in ("real, source names", "real", "control")] + [(z.type == "control").sum()]
                         for r, z in y.groupby("rep")} for k, y in x.groupby(["s", "g"])}
                ks = list(A); f = lambda S: np.array([(S[0] - S[2]) / S[3], (S[1] - S[2]) / S[3]])
                obs = f(sum(np.array(v) for k in ks for v in A[k].values())); B = []
                for _ in range(2000):
                    S = np.zeros(4)
                    for i in rng.integers(len(ks), size=len(ks)):
                        v = list(A[ks[i]].values()); S += sum(np.array(v[j]) for j in rng.integers(len(v), size=len(v)))
                    B.append(f(S) if S[3] else [np.nan] * 2)
                lo, hi = np.nanpercentile(B, [2.5, 97.5], axis=0)
                res.append(dict(judge=m, size=band, label=lab, source_names_minus_control=obs[0], lo=lo[0], hi=hi[0], brief_wording_minus_control=obs[1], lo_w=lo[1], hi_w=hi[1]))
    r = pd.DataFrame(res); r.round(4).to_csv(OUT / "judge_differences.csv", index=False); print(r[r.label.isin(["abstractive", "unsupported"])].round(3).to_string())


def words():
    """Same bootstrap (graphs, then briefs) on the added control, plus the published labels split by whether both ends match a source node."""
    rng = np.random.default_rng(0); res = []
    for m in ("luna", "terra"):
        d = pd.read_csv(OUT / f"judge_words_{m}.csv")
        for band, x in (("all", d), ("16", d[d.N <= 16]), ("24-96", d[(d.N > 16) & (d.N <= 96)]), ("128-256", d[d.N >= 128])):
            A = [[[z[z.type == t].label.eq("abstractive").sum() for t in ("real", "control, brief wording")] + [len(z) / 2] for _, z in y.groupby("rep")] for _, y in x.groupby(["s", "g"])]
            f = lambda S: (S[0] - S[1]) / S[2]; obs = sum(np.array(v) for a in A for v in a)
            B = [f(sum(np.array(A[i][j]) for i in rng.integers(len(A), size=len(A)) for j in rng.integers(len(A[i]), size=len(A[i])))) for _ in range(2000)]
            res.append(dict(judge=m, size=band, pairs=int(obs[2]), real=obs[0] / obs[2], control=obs[1] / obs[2], diff=f(obs), lo=np.percentile(B, 2.5), hi=np.percentile(B, 97.5)))
    r = pd.DataFrame(res); r.round(4).to_csv(OUT / "judge_words_summary.csv", index=False); print("\nabstractive, brief wording\n", r.round(3).to_string())
    p = pd.read_csv(HERE.parent / "experiments/out_spine/judge_labels.csv")
    q = p.groupby(["arm", "grounded"]).llm_label.value_counts(normalize=True).unstack(fill_value=0); q["n"] = p.groupby(["arm", "grounded"]).size()
    q.round(4).to_csv(OUT / "judge_published_by_match.csv"); print("\npublished labels\n", q.round(2).to_string())
    print(p.groupby(["regime", "grounded"]).llm_label.value_counts(normalize=True).unstack(fill_value=0).round(2).to_string(), "\n", p.groupby("regime").grounded.mean())


if __name__ == "__main__":
    if sys.argv[1] == "analyse":
        analyse(); words()
    elif sys.argv[1] == "words":
        run(sys.argv[2], int(sys.argv[3]), word_batches, "judge_words")
    else:
        run(sys.argv[2], int(sys.argv[3]))
