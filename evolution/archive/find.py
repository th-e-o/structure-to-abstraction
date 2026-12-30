"""Find the topics that enter or leave the news before any brief is written. Design in PROTOCOL.md.
Usage: python evolution/archive/find.py /folder wikinews_en | globalvoices      list-level scores, no model call (vectors and codes are read from disk)
"""
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "topics"), str(HERE.parent / "articles"), str(HERE.parent)]
import choose as C
from find_topics import GUARD, T0, W, load

GENERIC = re.compile(r"WORLD|TYPE|TOPICS|LANGUAGES?|SPECIAL|Quick Reads|Weblog|Feature|Announcements|Good News|Citizen Media|Breaking News|Ideas|Photography|Global Voices Podcast|Obituary|Humor|"
                     r"(?:English|Spanish|Russian|Arabic|French|Chinese|Portuguese|Japanese|Korean|Farsi|Macedonian|Bangla|Ukrainian|Serbian|Malagasy|Greek|German|Bahasa|Filipino|Burmese|Tajik|Bulgarian|Hebrew|"
                     r"Azerbaijani|Italian|Hungarian|Turkish|Croatian|Kurdish|Polish|Armenian|Kazakh|Slovak|Urdu|Kyrgyz|Hindi|Swahili|Bosnian|Czech|Catalan|Uzbek|Belarusian|Tetum|Nepali|French Creoles|Romanian|"
                     r"Georgian|Albanian|Indonesian|Thai|Amharic|Dutch|Malayalam|Turkmen|Danish|Khmer|Mongolian|Uyghur|Slovenian|Tibetan)", re.I)
K, SHARE, ARCHIVE = 20, .30, 1000                          # neighbours, share of their votes to file an article, smallest archive


def vectors(folder):
    e = Path(folder) / "emb"; ids = np.load(e / "ids.npy"); fs = sorted(e.glob("[0-9]*.npy"), key=lambda f: int(f.stem))
    v = np.vstack([np.load(f) for f in fs]); return dict(zip(ids[:len(v)], range(len(v)))), v


def categories(folder, d, source):
    if source == "wikinews_en":
        s = C.categories(folder, d); return [{c for c in z if not C.INTERNAL.search(c)} for z in s]
    f = Path(folder) / f"categories_{source}.pkl"
    if not f.exists():
        c = {}
        for g in sorted(Path(folder).glob("by-*.csv.gz")):
            x = pd.read_csv(g, usecols=["id", "source_id", "publisher_categories"]); x = x[x.source_id == source]
            c.update({i: json.loads(v) if isinstance(v, str) else [] for i, v in zip(x.id, x.publisher_categories)})
        pd.Series([[t for t in c.get(i, []) if not GENERIC.fullmatch(t)] for i in d.id], index=d.id).to_pickle(f)
    return [set(z) for z in pd.read_pickle(f)]


def windows(folder, source, days, least=20):
    d = load(folder); d = d[d.source_id == source].reset_index(drop=True); cats = categories(folder, d, source); p = ((d.t - T0).dt.days // days).values; vol = np.bincount(p)
    size = collections.Counter(c for z in cats for c in z)
    for st in range(GUARD, len(vol) - W - GUARD + 1, W):
        if vol[st:st + W].min() < least:
            continue
        ix = np.flatnonzero((p >= st - GUARD) & (p < st + W)); q = p[ix] - st + GUARD; ref = collections.defaultdict(set)
        for r, i in enumerate(ix):
            for c in cats[i]:
                if source != "wikinews_en" or size[c] <= 150:
                    ref[c].add(r)
        R = []
        for c, a in sorted(ref.items()):
            a = np.array(sorted(a)); w = a[q[a] >= GUARD]
            if len(w) >= 3:
                R.append(dict(name=c, set=frozenset(w.tolist()), kind=C.rule(np.bincount(q[a], minlength=GUARD + W))))
        yield dict(st=st, y=d.iloc[ix].reset_index(drop=True), q=q, vol=vol[st - GUARD:st + W], R=R, old=np.flatnonzero(p < st - GUARD), cats=cats, d=d)


def filed(w, pos, V, k=K, share=SHARE):
    """File each article of the window under the categories of its nearest neighbours in the archive, which ends before the window and its quiet periods."""
    if len(w["old"]) < ARCHIVE:
        return None
    A = V[[pos[i] for i in w["d"].id.values[w["old"]]]].astype(np.float32); B = V[[pos[i] for i in w["y"].id]].astype(np.float32); out = []
    for b in np.array_split(B, max(1, len(B) // 500)):
        S = b @ A.T; N = np.argpartition(-S, k, axis=1)[:, :k]
        for s, n in zip(S, N):
            g = np.exp((s[n] - s[n].max()) / .05); v = collections.Counter()
            for x, j in zip(g / g.sum(), n):
                for c in w["cats"][w["old"][j]]:
                    v[c] += x
            out.append({c for c, x in v.items() if x >= share})
    return out


def scores(w, coded, n=20):
    c = C.candidates(w["y"].assign(names=coded), w["q"], w["vol"]); C.N = n; ch = C.pick(c, "mixed"); C.N = 10
    r, g, _, _ = C.score(ch, w["R"], "mixed"); top, *_ = C.score(c, w["R"], "mixed"); return r, g, top, ch


def clustered(w, pos, V, least=5, most=.6, how="average", center=True):
    """Groups of similar articles, at every level of a hierarchical clustering. No archive and no name needed; each group is a candidate topic."""
    from scipy.cluster.hierarchy import linkage
    B = V[[pos[i] for i in w["y"].id]].astype(np.float32); B = B - B.mean(0) if center else B; B /= np.linalg.norm(B, axis=1, keepdims=True); n = len(B)
    sets = [{i} for i in range(n)]; out = [set() for _ in range(n)]
    for k, (a, b, _, m) in enumerate(linkage(B, how, metric="euclidean" if how == "ward" else "cosine")):
        sets.append(sets[int(a)] | sets[int(b)])
        if least <= m <= most * n:
            for i in sets[-1]:
                out[i].add(f"group {k}")
    return out


def shuffled(coded, rng):
    """Control: the same groups, given to other articles."""
    return [coded[i] for i in rng.permutation(len(coded))]


def test(folder, source, out):
    from run import test as T
    pos, V = vectors(folder); rows = []
    for days in (7, 14):
        for w in windows(folder, source, days):
            ch = sum(1 for r in w["R"] if r["kind"])
            if not ch:
                continue
            N = list(w["y"].names); G = clustered(w, pos, V); rng = np.random.default_rng([days, w["st"]]); X = shuffled(G, rng)
            for m, c in (("names", N), ("groups", G), ("groups+names", [a | b for a, b in zip(G, N)]), ("shuffled+names", [a | b for a, b in zip(X, N)])):
                for n in (10, 20):
                    r, g, top, _ = scores(w, c, n); rows.append(dict(days=days, start=w["st"], method=m, n=n, recall=r, precision=g, ceiling=top, changes=ch, articles=int((w["q"] >= GUARD).sum())))
    d = pd.DataFrame(rows); d.round(4).to_csv(out / f"{source}_windows.csv", index=False)
    print(d.groupby(["days", "n", "method"])[["recall", "precision", "ceiling", "changes"]].mean().round(3).assign(windows=d.groupby(["days", "n", "method"]).size())); rng = np.random.default_rng(0); t = []
    for days in (7, 14):
        for n in (20, 10):
            k = d[(d.days == days) & (d.n == n)].pivot(index="start", columns="method", values="recall")
            t += [dict(days=days, topics=n, contrast=f"{a} - {b}", **T(k[a] - k[b], rng)) for a, b in (("groups+names", "names"), ("groups+names", "shuffled+names"), ("groups", "names"), ("shuffled+names", "names"))]
    t = pd.DataFrame(t); t.round(4).to_csv(out / f"{source}_tests.csv", index=False); print(t.round(3).to_string())


if __name__ == "__main__":
    test(sys.argv[1], sys.argv[2], HERE / "out")
