"""Evolving graphs with planted changes, and the texts given to the writer. No model call.
Usage: python evolution/graphs.py      checks the design of the 48 graphs and shows one relation of each type
"""
import numpy as np

from pool import PAIRS

GRAPHS, MONTHS = 48, 8
TYPES = ["appears", "vanishes", "reverses", "episode"]
WORD = {1: "pushes up", -1: "pushes down"}


def graph(g):
    """List of relations in prompt order: a, b, type, strong, sign0, month of change, series (signed article counts)."""
    rng = np.random.default_rng([2026, g])
    cells = [(t, s) for t in TYPES for s in (True, False) for _ in range(5)] + \
            [("stable", s) for s in (True, False) for _ in range(12)]
    out = []
    for i, c in zip(rng.permutation(64), rng.permutation(64)):
        (a, b), (typ, strong) = PAIRS[i], cells[c]
        sign, k = int(rng.choice([1, -1])), int(rng.integers(4, 7))
        n = rng.integers(10, 19, MONTHS) if strong else rng.integers(1, 4, MONTHS)
        m = np.arange(1, MONTHS + 1)
        state = {"stable": np.ones(MONTHS), "appears": m >= k, "vanishes": m < k, "reverses": np.where(m < k, 1, -1),
                 "episode": np.where((m == k) | (m == k + 1), -1, 1)}[typ]
        out.append(dict(a=a, b=b, type=typ, strong=strong, sign=sign, month=k if typ != "stable" else 0,
                        series=[int(x) for x in sign * n * state.astype(int)]))
    return out


def last_sign(r):
    """Latest direction seen in the news (for a relation that vanished, the one before it vanished)."""
    return int(np.sign([x for x in r["series"] if x][-1]))


def snapshots(G):
    return "\n\n".join(f"MONTH {m + 1}\n" + "\n".join(
        f"{r['a']} --{WORD[int(np.sign(r['series'][m]))]}--> {r['b']} ({abs(r['series'][m])} articles)"
        for r in G if r["series"][m]) for m in range(MONTHS))


def changes(r):
    """Changes read from the series alone, as a program would do on a real graph."""
    s, out = [int(np.sign(x)) for x in r["series"]], []
    for m in range(1, MONTHS):
        if s[m] != s[m - 1]:
            out.append((m + 1, s[m - 1], s[m]))
    return out


def log(G):
    lines = []
    for r in G:
        c = changes(r)
        if not c:
            continue
        mean = lambda x: round(float(np.mean([abs(v) for v in x if v])))
        parts = []
        for m, old, new in c:
            parts.append(f"from month {m}, {WORD[new]}" if new and old else
                         f"enters the news in month {m}: {WORD[new]}" if new else f"leaves the news in month {m}")
        start = f"{WORD[c[0][1]]} until month {c[0][0] - 1}; " if c[0][1] else ""
        lines.append(f"{r['a']} -> {r['b']}: {start}{'; '.join(parts)} (about {mean(r['series'])} articles a month)")
    return "\n".join(lines)


def sentence(r):
    a, b, w, o = r["a"], r["b"], WORD[r["sign"]], WORD[-r["sign"]]
    a = a[0].upper() + a[1:]
    return {"stable": f"{a} {w} {b} throughout, without change.",
            "appears": f"From month {r['month']}, a new narrative appears: {a} {w} {b}.",
            "vanishes": f"The narrative that {a} {w} {b} disappears from the news in month {r['month']}.",
            "reverses": f"{a} {w} {b} at first, but the narrative reverses in month {r['month']}: it then {o} {b}.",
            "episode": f"{a} {w} {b}, except in months {r['month']} and {r['month'] + 1}, when the narrative briefly "
                       f"says that it {o} {b}, before it returns to the first direction."}[r["type"]]


def random_selection(G, words, rng):
    """Changes that fit in the same number of words, drawn at random and written with the fixed sentences."""
    ch = [i for i, r in enumerate(G) if r["type"] != "stable"]
    kept, n = [], 0
    for i in rng.permutation(ch):
        n += len(sentence(G[i]).split())
        if n > words:
            break
        kept.append(int(i))
    return kept


if __name__ == "__main__":
    import collections
    pos, typ_by_pair = collections.defaultdict(list), collections.defaultdict(set)
    for g in range(GRAPHS):
        G = graph(g)
        assert len({(r["a"], r["b"]) for r in G}) == 64
        n = collections.Counter((r["type"], r["strong"]) for r in G)
        assert all(n[t, s] == 5 for t in TYPES for s in (True, False)) and n["stable", True] == n["stable", False] == 12
        assert log(G).count("\n") == 39
        for i, r in enumerate(G):
            c = changes(r)                                      # the planted type must be recoverable from the data
            want = dict(stable=0, appears=1, vanishes=1, reverses=1, episode=2)[r["type"]]
            assert len(c) == want and (not c or c[0][0] == r["month"])
            pos[r["type"]].append(i); typ_by_pair[r["a"], r["b"]].add(r["type"])
    print("mean place in the list", {t: round(float(np.mean(v)), 1) for t, v in pos.items()})
    print("types taken by each pair, min", min(map(len, typ_by_pair.values())))
    G = graph(0)
    for t in TYPES + ["stable"]:
        r = next(r for r in G if r["type"] == t); print(f"\n{t:9}{r['series']}\n  {sentence(r)}")
    print("\n" + snapshots(G)[:300]); print("\n" + "\n".join(log(G).split("\n")[:6]))
    print("\ncharacters: snapshots", len(snapshots(G)), "log", len(log(G)))
    rng = np.random.default_rng(0)
    print("random selection, 300 words:", np.mean([len(random_selection(graph(g), 300, rng)) for g in range(GRAPHS)]), "changes of 40")
