"""Choose the topics to follow in a news stream, by counting only. Design in PROTOCOL.md.
Usage: python evolution/topics/choose.py /folder dev | test      dev: windows before 2008; test: from 2008
"""
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "articles"), str(HERE.parent)]
from find_topics import GUARD, T0, W, load

OUT, N, MIN = HERE / "out", 10, 5
INTERNAL = re.compile(r"wikinewsie|WWC|contest|student work|wikinews|unsorted|original reporting|photo essay|match reports|audio reports|interviews", re.I)


def categories(folder, d):
    cache = Path(folder) / "categories.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    c = {}
    for f in sorted(Path(folder).glob("by-*.csv.gz")):
        x = pd.read_csv(f, usecols=["id", "source_id", "publisher_categories"]); x = x[x.source_id == "wikinews_en"]
        c.update({i: json.loads(v) if isinstance(v, str) else [] for i, v in zip(x.id, x.publisher_categories)})
    s = pd.Series([set(c.get(i, [])) for i in d.id], index=d.id); s.to_pickle(cache)
    return s


def rule(s, k_off=0):
    """enters, leaves or None on history + window (12 counts)."""
    for k in (3, 4, 5):
        if s[GUARD:GUARD + k].min() >= 1 and s[GUARD:GUARD + k].sum() >= 1.5 * k and s[GUARD + k:].sum() <= 1:
            return "leaves"
        if s[-k:].min() >= 1 and s[-k:].sum() >= 1.5 * k and s[:-k].sum() <= 1:
            return "enters"
    return None


def burst(s, vol):
    """Best stretch of high presence against a constant rate. Returns gain in log-likelihood, direction, and the stretch."""
    n = len(s); best = (0.0, "stays", (0, n)); S, V = np.r_[0, np.cumsum(s)], np.r_[0, np.cumsum(vol)]
    ll = lambda a, v: a * np.log(a / v) if a > 0 else 0.0
    base = ll(S[-1], V[-1])
    for i in range(n):
        for j in range(i + 2, n + 1):
            a, v = S[j] - S[i], V[j] - V[i]; b, u = S[-1] - a, V[-1] - v
            if u <= 0 or a / v <= (b / u if u else 0) or j <= GUARD:
                continue
            g = ll(a, v) + ll(b, u) - base
            if g > best[0]:
                best = (g, "enters" if j == n and i > GUARD else "leaves" if j < n and i <= GUARD else "episode" if j < n else "stays", (i, j))
    return best


def candidates(y, q, vol):
    """Names with their article sets; names that cover the same articles are merged under the most frequent one."""
    ids = collections.defaultdict(set)
    for r, z in enumerate(y.names):
        for t in z:
            ids[t].add(r)
    inw = np.asarray(q) >= GUARD; out = []
    for t, a in ids.items():
        a = np.array(sorted(a)); w = a[inw[a]]
        if len(w) >= MIN:
            out.append(dict(name=t, set=frozenset(w.tolist()), s=np.bincount(q[a], minlength=GUARD + W)))
    out.sort(key=lambda c: (-len(c["set"]), c["name"])); kept = []
    for c in out:
        if not any(len(c["set"] & k["set"]) / len(c["set"] | k["set"]) >= .5 for k in kept):
            kept.append(c)
    for c in kept:
        c["rule"] = rule(c["s"]); c["gain"], c["dir"], c["span"] = burst(c["s"], vol)
    return kept


def pick(c, method, rng=None):
    if method == "random":
        return [c[i] for i in rng.permutation(len(c))[:N]]
    if method == "frequent":
        return c[:N]
    if method == "ceiling":                                           # every candidate name: what no ranking can exceed
        return c
    if method == "rule":
        return [x for x in c if x["rule"]][:N]
    b = sorted(c, key=lambda x: -x["gain"])
    if method == "mixed":                                             # clear entries and exits first, then the strongest unfinished ones
        first = [x for x in b if x["rule"]]
        return (first + [x for x in b if not x["rule"] and x["dir"] in ("enters", "leaves")] + [x for x in b if x["dir"] == "episode" and not x["rule"]])[:N]
    return b[:N]


def direction(x, method):
    return x["rule"] if method == "rule" or (method == "mixed" and x["rule"]) else x["dir"]


def windows(folder, days, part):
    d = load(folder); d = d[d.source_id == "wikinews_en"].reset_index(drop=True); cats = categories(folder, d)
    size = collections.Counter(c for z in cats for c in z); p = ((d.t - T0).dt.days // days).values; vol = np.bincount(p)
    for st in range(GUARD, len(vol) - W - GUARD + 1, W):
        early = T0 + pd.Timedelta(days=int(days * st)) < pd.Timestamp("2008-01-01", tz="UTC")
        if vol[st:st + W].min() < 20 or early != (part == "dev"):
            continue
        m = (p >= st - GUARD) & (p < st + W); y = d[m].reset_index(drop=True); q = p[m] - st + GUARD
        ref = collections.defaultdict(set)
        for r, i in enumerate(y.id):
            for c in cats[i]:
                if size[c] <= 150 and not INTERNAL.search(c):
                    ref[c].add(r)
        R = []
        for c, a in sorted(ref.items()):                              # fixed order, whatever the run
            a = np.array(sorted(a)); w = a[q[a] >= GUARD]
            if len(w) >= 3:
                R.append(dict(name=c, set=frozenset(w.tolist()), kind=rule(np.bincount(q[a], minlength=GUARD + W))))
        after = d[(p >= st + W) & (p < st + W + GUARD)]
        yield st, y, q, vol[st - GUARD:st + W], R, after


def score(chosen, R, method):
    J = lambda a, b: len(a & b) / len(a | b)
    ch = [r for r in R if r["kind"]]
    hit = [any(J(x["set"], r["set"]) >= .3 and direction(x, method) == r["kind"] for x in chosen) for r in ch]
    good = [any(J(x["set"], r["set"]) >= .3 for r in R) for x in chosen]
    return np.mean(hit) if ch else np.nan, np.mean(good) if chosen else np.nan, len(ch), len(chosen)


def main(folder, part):
    from run import test
    rows, ends, show = [], [], []
    for days in (14, 7):
        for st, y, q, vol, R, after in windows(folder, days, part):
            c = candidates(y, q, vol)
            for m in ("random", "frequent", "rule", "burst", "mixed", "ceiling"):
                reps = [score(pick(c, m, np.random.default_rng([st, i])), R, m) for i in range(20 if m == "random" else 1)]
                r, g, n, k = np.mean(np.array(reps, float), axis=0)
                rows.append(dict(days=days, start=st, method=m, recall=r, precision=g, changes=n, chosen=k))
            show.append((days, st, [f"{x['name']} ({direction(x, 'mixed')})" for x in pick(c, "mixed")], [r["name"] + " " + r["kind"] for r in R if r["kind"]]))
            for x in c:
                if x["rule"] == "leaves":
                    ends.append(dict(days=days, start=st, topic=x["name"], silence=int((np.cumsum(x["s"][::-1]) <= 0).sum()), back=int(sum(x["name"] in z for z in after.names))))
    d = pd.DataFrame(rows); e = pd.DataFrame(ends); OUT.mkdir(exist_ok=True)
    d.round(4).to_csv(OUT / f"{part}_windows.csv", index=False); e.to_csv(OUT / f"{part}_endings.csv", index=False)
    print(d.groupby(["days", "method"])[["recall", "precision", "changes", "chosen"]].mean().round(3)); rng = np.random.default_rng(0); T = []
    for days in (14, 7):
        t = d[d.days == days].pivot(index="start", columns="method", values="recall").dropna()
        T += [dict(days=days, contrast=f"mixed - {o}", **test(t.mixed - t[o], rng)) for o in ("frequent", "burst", "rule", "random")]
    T = pd.DataFrame(T); T.round(4).to_csv(OUT / f"{part}_tests.csv", index=False); print(T.round(3).to_string())
    e["returns"] = e.back >= 2; print(e.groupby(["days", "silence"]).returns.agg(["mean", "size"]).round(2)); print("all", round(e.returns.mean(), 3), len(e))
    for x in show[:4] + show[-3:]:
        print(x)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
