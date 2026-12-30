"""Test D of PROTOCOL_3.md: how much can a program condense? No model. Usage: python graph_tests/condense.py DATA_DIR
DATA_DIR/<name>/train.csv (head,relation,tail): Kinship, UMLS, WN18RR, FB15k-237, from huggingface.co/datasets/VLyb/<name>."""
import heapq
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def adjacency(E):
    V = sorted({v for e in E for v in e}, key=str); ix = {v: i for i, v in enumerate(V)}; A = np.zeros((len(V), len(V)), int)
    for a, b in E:
        if a != b:
            A[ix[a], ix[b]] = A[ix[b], ix[a]] = 1
    return A, V


def list_cost(pairs):
    """Items named once per hub: one name per link plus one per hub used (greedy choice of hubs)."""
    nb = {}
    for a, b in pairs:
        if a == b:
            nb.setdefault(a, set()).add((a,)); continue
        nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
    left = {k: set(v) for k, v in nb.items()}; hubs = []; heap = [(-len(v), str(k), k) for k, v in left.items()]; heapq.heapify(heap)
    while heap:
        c, _, h = heapq.heappop(heap)
        if not left[h]:
            continue
        if -c != len(left[h]):
            heapq.heappush(heap, (-len(left[h]), str(h), h)); continue
        hubs.append((h, sorted(left[h], key=str)))
        for x in left[h]:
            if not isinstance(x, tuple):
                left[x].discard(h)
        left[h] = set()
    return hubs


def describe(A, groups):
    """Lossless text for a partition: definitions, items between groups, exceptions. Returns cost and parts."""
    k = len(groups); Z = np.zeros((k, len(A)), int)
    for g, m in enumerate(groups):
        Z[g, m] = 1
    C = Z @ A @ Z.T; rules, exc, rest = [], [], []
    for g, h in np.argwhere(np.triu(C)).tolist():
        a, b = groups[g], groups[h]
        if len(a) == len(b) == 1:
            rest.append((a[0], b[0])); continue
        sub = A[np.ix_(a, b)]
        if g == h:
            sub = np.triu(sub, 1); N, e = len(a) * (len(a) - 1) // 2, C[g, g] // 2
        else:
            N, e = len(a) * len(b), C[g, h]
        if N > 1 and 1 + 2 * (N - e) < e:
            rules.append((g, h)); mask = np.triu(np.ones_like(sub), 1) if g == h else np.ones_like(sub)
            exc += [(a[i], b[j]) for i, j in zip(*np.nonzero(mask - sub))]
        else:
            rest += [(a[i], b[j]) for i, j in zip(*np.nonzero(sub))]
    used = {g for r in rules for g in r if len(groups[g]) > 1}
    name = lambda g: f"G{g}" if len(groups[g]) > 1 else int(groups[g][0])
    items = list_cost([(name(a), name(b)) for a, b in rules] + [(int(a), int(b)) for a, b in rest])
    cost = sum(len(v) + 1 for _, v in items) + 2 * len(exc) + sum(len(groups[g]) + 1 for g in used)
    return cost, dict(groups={g: [int(x) for x in groups[g]] for g in used}, items=items, exceptions=[(int(a), int(b)) for a, b in exc])


def condense(A):
    """Merge two groups at a time by the saving in names; keep the cheapest step, measured on the real text."""
    n = len(A); groups = [[i] for i in range(n)]; C = A.astype(float).copy(); s = np.ones(n); best = describe(A, groups); plain = best[0]; worse = 0

    def pay(e, N):
        return np.where(e == 0, 0, np.minimum(e, 1 + 2 * (N - e)))
    for step in range(n - 2):
        k = len(groups); N = np.outer(s, s); P = pay(C, N); np.fill_diagonal(P, 0); own = pay(np.diag(C) / 2, s * (s - 1) / 2); row = P.sum(1) + own; gain = np.full((k, k), -np.inf)
        for g in range(k):
            share = C[g] @ C > 0; share |= C[g] > 0; share[: g + 1] = False; hs = np.flatnonzero(share)
            if not len(hs):
                continue
            e = C[g] + C[hs]; NN = (s[g] + s[hs])[:, None] * s; new = pay(e, NN); new[np.arange(len(hs)), hs] = 0; new[:, g] = 0
            inside = C[g, g] / 2 + C[hs, hs] / 2 + C[g, hs]; t = s[g] + s[hs]
            define = t + 1 - (s[g] + 1) * (s[g] > 1) - (s[hs] + 1) * (s[hs] > 1)
            gain[g, hs] = row[g] + row[hs] - P[g, hs] - new.sum(1) - pay(inside, t * (t - 1) / 2) - define
        g, h = np.unravel_index(gain.argmax(), gain.shape)
        if not np.isfinite(gain[g, h]):
            break
        C[g] += C[h]; C[:, g] += C[:, h]; keep = np.arange(k) != h; C = C[np.ix_(keep, keep)]; s[g] += s[h]; s = s[keep]; groups[g] = groups[g] + groups[h]; groups.pop(h)
        now = describe(A, groups)
        if now[0] < best[0]:
            best, worse = now, 0
        else:
            worse += 1
            if worse > 40:
                break
    return plain, *best


def rewire(A, seed):
    G = nx.from_numpy_array(A); m = G.number_of_edges()
    if m > .9 * len(A) * (len(A) - 1) / 2:
        return A
    rng = np.random.default_rng(seed); E = [list(e) for e in G.edges()]; B = A.copy()
    for a in rng.integers(m, size=(20 * m, 2)):
        if a[0] == a[1]:
            continue
        (u, v), (x, y) = E[a[0]], E[a[1]]
        if rng.random() < .5:
            x, y = y, x
        if len({u, v, x, y}) < 4 or B[u, y] or B[x, v]:
            continue
        B[u, v] = B[v, u] = B[x, y] = B[y, x] = 0; B[u, y] = B[y, u] = B[x, v] = B[v, x] = 1; E[a[0]], E[a[1]] = [u, y], [x, v]
    return B


def guess(A, seed, three=False):
    """Hide 10 % of links; Adamic-Adar against absent pairs, one end replaced by the absent node of closest degree.
    three: paths of length 3 instead (added after the check run: planted groups are linked to other groups, so members share no neighbour with their targets)."""
    rng = np.random.default_rng(seed); e = np.argwhere(np.triu(A)); h = e[rng.permutation(len(e))[: max(5, len(e) // 10)]]; B = A.copy(); B[h[:, 0], h[:, 1]] = B[h[:, 1], h[:, 0]] = 0
    d = B.sum(1); w = np.where(d > 1, 1 / np.log(np.maximum(d, 2)), 0); S = (B * w) @ B; r = []
    if three:
        q = 1 / np.sqrt(np.maximum(d, 1)); S = B @ (B * np.outer(q, q)) @ B
    for a, b in h:
        if rng.random() < .5:
            a, b = b, a
        c = np.flatnonzero((A[a] == 0) & (np.arange(len(A)) != a))
        if len(c):
            gap = np.abs(np.log1p(d[c]) - np.log1p(d[b])); c = rng.choice(c[gap == gap.min()]); r.append((S[a, b] > S[a, c]) + .5 * (S[a, b] == S[a, c]))
    return np.mean(r)


def planted(x, seed, n=64, k=8, links=8):
    rng = np.random.default_rng([seed, int(100 * x)]); lab = rng.permutation(np.repeat(np.arange(k), n // k)); pairs = [(a, b) for a in range(k) for b in range(a + 1, k)]
    R = [pairs[i] for i in rng.choice(len(pairs), links, replace=False)]; T = np.zeros((k, k), int)
    for a, b in R:
        T[a, b] = T[b, a] = 1
    A = T[np.ix_(lab, lab)].copy(); e = np.argwhere(np.triu(A)); out = e[rng.permutation(len(e))[: round(x * len(e))]]; free = np.argwhere(np.triu(1 - A, 1)); new = free[rng.permutation(len(free))[: len(out)]]
    if x == 1:
        allp = np.argwhere(np.triu(np.ones_like(A), 1)); new = allp[rng.permutation(len(allp))[: len(e)]]
    A[out[:, 0], out[:, 1]] = A[out[:, 1], out[:, 0]] = 0; A[new[:, 0], new[:, 1]] = A[new[:, 1], new[:, 0]] = 1
    return A, lab, R


def walk(E, seed, n=256):
    G = nx.Graph([(a, b) for a, b in E if a != b]); G = G.subgraph(max(nx.connected_components(G), key=len))
    if len(G) <= n:
        return list(G.edges())
    rng = np.random.default_rng(seed); V = sorted(G); v = V[rng.integers(len(V))]; seen = {v}; start = v
    while len(seen) < n:
        v = start if rng.random() < .1 else sorted(G[v])[rng.integers(G.degree(v))]; seen.add(v)
    return list(G.subgraph(seen).edges())


def graphs(data):
    _a, sys.argv = sys.argv, sys.argv[:1]
    sys.path[:0] = [str(HERE), str(HERE.parent / "omissions")]
    import omissions as O
    from maths import world
    sys.argv = _a; out = []
    for g in (8, 16, 32, 64):
        f = O.features(g)[0]; f = f[f.connector == 0]; out.append((f"news, {4 * g} nodes", 0, list(zip(f.i, f.j))))
    out.append(("news, whole graph", 0, sorted(O.E0))); out.append(("implications", 0, world("real")[1]))
    for n in ("Kinship", "UMLS", "WN18RR", "FB15k-237"):
        t = pd.read_csv(Path(data) / n / "train.csv", dtype=str, keep_default_na=False); E = sorted(set(zip(t["head"], t["tail"])))
        big = t.relation.value_counts().index[:5]         # added after the check run: all relations together make Kinship a complete graph
        for k, z in enumerate(big):
            out.append((n + ", one relation", k, walk(sorted(set(map(tuple, t[t.relation == z][["head", "tail"]].values))), 0)))
        for s in range(5):
            w = walk(E, s); out.append((n, s, w))
            if len({v for e in w for v in e}) < 256:
                break
    G = [(n, s, adjacency(E)[0]) for n, s, E in out]
    return G + [(f"planted, {round(100 * x)} % moved", s, planted(x, s)[0]) for x in (0, .1, .2, .4, 1) for s in range(10)]


def one(job):
    n, s, r, A = job
    if r:
        A = rewire(A, r)
    p, c, x = condense(A)
    return dict(graph=n, sample=s, control=r, nodes=len(A), relations=int(A.sum() // 2), plain=p, condensed=c, saving=1 - c / p, groups=len(x["groups"]), exceptions=len(x["exceptions"]), guess=np.mean([guess(A, i) for i in range(20)]), guess3=np.mean([guess(A, i, True) for i in range(20)]))


if __name__ == "__main__":
    G = graphs(sys.argv[1]); jobs = [(n, s, r, A) for n, s, A in G for r in range(4 if n.startswith("planted") or "whole" in n else 21)]; jobs.sort(key=lambda j: -len(j[3]) - j[3].sum())
    if len(sys.argv) > 2:                                  # quick check on a few graphs
        jobs = [j for j in jobs if len(j[3]) < 200 and j[2] < 2]
    with ProcessPoolExecutor(4) as ex:
        d = pd.DataFrame(ex.map(one, jobs))
    if len(sys.argv) == 2:
        d.round(5).to_csv(OUT / "condense.csv", index=False)
    rows = []
    for n, x in d.groupby("graph", sort=False):
        o, c = x[x.control == 0], x[x.control > 0]; m = c.groupby("sample")[["saving", "guess", "guess3"]].mean()
        rows.append(dict(graph=n, samples=len(o), nodes=o.nodes.mean(), relations=o.relations.mean(), plain=o.plain.mean(), condensed=o.condensed.mean(), saving=o.saving.mean(), saving_control=m.saving.mean(), control_max=c.saving.max(), guess=o.guess.mean(), guess_control=m.guess.mean(), guess3=o.guess3.mean(), guess3_control=m.guess3.mean(), groups=o.groups.mean()))
    t = pd.DataFrame(rows); print(t.round(3).to_string())
    if len(sys.argv) == 2:
        t.round(5).to_csv(OUT / "condense_summary.csv", index=False)
