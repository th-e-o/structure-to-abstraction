"""Find, by counting only, the topics that enter or leave the news in real dated articles. No model call.

Corpus: CommonsWire (https://huggingface.co/datasets/obadakr/commonswire), pinned revision, English Wikinews and Global Voices.
Usage: python evolution/articles/find_topics.py /folder/with/csv     (files csv/by/by-2006.csv.gz ... by-2026.csv.gz)
Writes a cache of the articles next to the data, and out/candidates.csv.
"""
import collections
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "out"
LEAD, W, GUARD = 25, 8, 4            # words of text shown after the headline; periods per window; quiet periods checked beyond it
T0 = pd.Timestamp("2006-01-02", tz="UTC")
STOP = set("""The A An In On At It He She They We I This That These Those But And Or If As For From With By To Of When While After Before Since Many Some
One Two Three New According However There Here His Her Its Their Our My Your You What Who How Why Where Not No Yes All Also Most More Last First Today
Yesterday Tomorrow January February March April May June July August September October November December Monday Tuesday Wednesday Thursday Friday Saturday
Sunday Global Voices Wikinews Photo Image File Blog Blogger Bloggers Twitter Facebook YouTube Internet Mr Mrs Dr President Prime Minister News Video Read
Earlier Meanwhile Now Just Over About During Another Both Several Following""".split())
CAP = re.compile(r"\b(?:[A-Z][\w'’\-]*[a-z0-9][\w\-]*|[A-Z]{2,})(?:\s(?:of\s|the\s|de\s|al\s)?(?:[A-Z][\w\-]*[a-z0-9]|[A-Z]{2,}))*")


def names(text):
    out = set()
    for s in CAP.findall(text):
        w = s.split()
        while w and w[0] in STOP: w = w[1:]
        while w and w[-1] in STOP: w = w[:-1]
        if w and len(" ".join(w)) > 3:
            out.add(" ".join(w))
    return out


def load(folder):
    cache = Path(folder) / "shown.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    D = []
    for f in sorted(glob.glob(f"{folder}/by-*.csv.gz")):
        d = pd.read_csv(f, usecols=["id", "source_id", "title", "published_at", "language", "credit_line", "url", "text"])
        D.append(d[(d.language == "en") & d.source_id.isin(["wikinews_en", "globalvoices"]) & (d.text.str.len() > 200)])
    d = pd.concat(D).drop_duplicates("id"); d["title"] = d.title.fillna("")
    d["t"] = pd.to_datetime(d.published_at, utc=True); d = d[d.t >= T0].sort_values(["t", "id"]).reset_index(drop=True)
    d["lead"] = [" ".join(x.split()[:LEAD]) for x in d.text]
    low, up = collections.Counter(), collections.Counter()
    for x in d.text.str.slice(0, 500):
        low.update(set(re.findall(r"\b[a-z][\w-]+", x))); up.update(set(re.findall(r"\b[A-Z][\w-]+", x)))
    ok = lambda t: not t.endswith(("'s", "’s")) and any(up[x] >= 6 and up[x] / (up[x] + low[x.lower()] + 1) > .9 for x in t.split())
    d["names"] = [{t for t in names(a) | names(b) if ok(t)} for a, b in zip(d.title, d.lead)]
    d["low"] = " " + (d.title + " | " + d.lead).str.lower().str.replace(r"[^\w]+", " ", regex=True) + " "
    d["full"] = " " + d.text.str.lower().str.replace(r"[^\w]+", " ", regex=True) + " "       # whole article, for the last check only
    d = d.drop(columns=["text", "language"]); d.to_pickle(cache)
    return d


def main(folder):
    d = load(folder); rows = []
    for days in (7, 14):
        for src, x in d.groupby("source_id"):
            p = ((x.t - T0).dt.days // days).values; vol = np.bincount(p)
            for st in range(GUARD, len(vol) - W - GUARD + 1, W):
                if vol[st:st + W].min() < 20:
                    continue
                y = x[(p >= st - GUARD) & (p < st + W + GUARD)]; q = p[(p >= st - GUARD) & (p < st + W + GUARD)] - st + GUARD
                cnt = collections.Counter(t for z in y.names for t in z)
                for t, c in cnt.items():
                    if c < 5:
                        continue
                    key = " " + re.sub(r"[^\w]+", " ", t.lower()).strip() + " "      # counted in any case, in headline or first words
                    s = np.bincount(q[y.low.str.contains(key, regex=False).values], minlength=W + 2 * GUARD)
                    kind = None
                    for k in (3, 4, 5):
                        for name, on, off in (("ends", s[GUARD:GUARD + k], s[GUARD + k:]), ("enters", s[GUARD + W - k:GUARD + W], s[:GUARD + W - k])):
                            if on.min() >= 1 and on.sum() >= 1.5 * k and off.sum() <= 1:
                                kind = (name, k)
                    if not kind and (s[GUARD:GUARD + W] >= 1).all():
                        kind = ("stays", W)
                    if kind:
                        rows.append(dict(days=days, source=src, start=st, topic=t, kind=kind[0], k=kind[1], total=int(s[GUARD:GUARD + W].sum()), series=json.dumps(s.tolist())))
    c = pd.DataFrame(rows); OUT.mkdir(exist_ok=True); c.to_csv(OUT / "candidates.csv", index=False)
    print(c.groupby(["days", "source", "kind"]).size().unstack())
    return c


if __name__ == "__main__":
    main(sys.argv[1])
