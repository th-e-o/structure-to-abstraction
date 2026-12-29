"""Real topics that enter or leave the news, and the press reviews shown to the writer. No model call.
Usage: python evolution/articles/build.py /folder/with/csv     after find_topics.py
Writes out/windows.json (topics, counts, article ids; no article text) and out/credits.csv.
"""
import collections
import json
import re
import sys

import numpy as np
import pandas as pd

from find_topics import GUARD, OUT, T0, W, load
from topics_kept import GROUP, GROUPS

STAYS, PER, DECOYS = 8, 2, 3        # lasting topics per window, their articles per period, topics absent from the window


def key(t):
    return " " + re.sub(r"[^\w]+", " ", t.lower()).strip() + " "


def has(col, names):
    m = np.zeros(len(col), bool)
    for n in names:
        m |= col.str.contains(key(n), regex=False).values
    return m


def shape(s):
    """enters, ends or None, by the rule of find_topics on a whole series (guard periods included)."""
    for k in (3, 4, 5):
        for name, on, off in (("ends", s[GUARD:GUARD + k], s[GUARD + k:]), ("enters", s[GUARD + W - k:GUARD + W], s[:GUARD + W - k])):
            if on.min() >= 1 and on.sum() >= 1.5 * k and off.sum() <= 1:
                return name, k
    return None


def main(folder):
    d = load(folder); c = pd.read_csv(OUT / "candidates.csv"); rng = np.random.default_rng(2026)
    wins, dropped = [], collections.Counter()
    for (days, src, st), x in c[c.topic.isin(GROUP)].groupby(["days", "source", "start"]):
        if not (x.kind != "stays").any():
            continue
        p = ((d.t - T0).dt.days // days).values
        y = d[(d.source_id == src).values & (p >= st - GUARD) & (p < st + W + GUARD)]; q = p[y.index] - st + GUARD
        count = lambda col, n: np.bincount(q[has(y[col], n)], minlength=W + 2 * GUARD)
        targets = []
        for g in sorted({GROUP[t] for t in x[x.kind != "stays"].topic}):
            s = count("low", GROUPS[g]); k = shape(s)                                # all the names of the subject counted together
            if not k:
                dropped["another name of the subject goes on"] += 1; continue
            f = count("full", GROUPS[g]); on = slice(GUARD, GUARD + k[1]) if k[0] == "ends" else slice(GUARD + W - k[1], GUARD + W)
            off = slice(GUARD + k[1], None) if k[0] == "ends" else slice(0, GUARD + W - k[1])
            if f[off].mean() > .25 * f[on].mean():
                dropped["still present inside the articles"] += 1; continue
            best = x[(x.kind != "stays") & x.topic.map(GROUP).eq(g)].sort_values("total").topic.iloc[-1]
            targets.append(dict(topic=best, names=GROUPS[g], group=g, kind=k[0], k=k[1], series=s[GUARD:GUARD + W].tolist()))
        if not targets:
            continue
        stay = c[(c.days == days) & (c.source == src) & (c.start == st) & (c.kind == "stays") & ~c.topic.isin(GROUP)].sample(frac=1, random_state=int(rng.integers(1e9)))
        inside = (q >= GUARD) & (q < GUARD + W); chosen, keep = [], np.zeros(len(y), bool)
        for t in targets:
            keep |= has(y.low, t["names"]) & inside
        for t in stay.topic:
            if len(chosen) == STAYS:
                break
            if any(key(t).strip() in key(o) or key(o).strip() in key(t) for o in [z["topic"] for z in chosen] + [n for z in targets for n in z["names"]]):
                continue
            m = has(y.low, [t]) & inside
            for i in range(GUARD, GUARD + W):
                j = np.where(m & (q == i))[0]; keep[rng.permutation(j)[:PER]] = True
            chosen.append(dict(topic=t, names=[t], kind="stays"))
        z = y[keep]; per = q[keep] - GUARD
        for t in chosen:
            t["series"] = np.bincount(per[has(z.low, t["names"])], minlength=W).tolist()
        others = [g for g in range(len(GROUPS)) if not has(z.low, GROUPS[g]).any()]
        dec = [dict(topic=GROUPS[g][0], names=GROUPS[g], kind="absent", series=[0] * W) for g in rng.choice(others, DECOYS, replace=False)]
        order = rng.permutation(len(z))                                              # order inside a period is drawn at random
        topics = targets + chosen + dec
        wins.append(dict(id=len(wins), days=int(days), source=src, start=int(st), first_day=str((T0 + pd.Timedelta(days=int(days * st))).date()),
                         topics=[topics[i] for i in rng.permutation(len(topics))], articles=[[int(per[i]), z.id.iloc[i]] for i in order]))
    # one event can be found with weekly and two-weekly periods, or in both sources: same subject, less than 120 days apart
    seen = []
    for w in wins:
        for t in w["topics"]:
            if t["kind"] in ("ends", "enters"):
                day = (pd.Timestamp(w["first_day"]) - pd.Timestamp("2006-01-01")).days
                hit = next((i for i, (g, a) in enumerate(seen) if g == t["group"] and abs(a - day) < 120), None)
                if hit is None:
                    seen.append((t["group"], day)); hit = len(seen) - 1
                t["event"] = hit
    (OUT / "windows.json").write_text(json.dumps(wins, ensure_ascii=False), encoding="utf-8")
    ids = sorted({a for w in wins for _, a in w["articles"]})
    d.set_index("id").loc[ids, ["title", "url", "credit_line"]].to_csv(OUT / "credits.csv")
    T = pd.DataFrame([dict(kind=t["kind"], days=w["days"], total=sum(t["series"]), event=t.get("event")) for w in wins for t in w["topics"]])
    print(len(wins), "windows,", len(seen), "events,", len(ids), "articles; dropped", dict(dropped))
    print(T.groupby(["kind", "days"]).total.agg(["size", "median", "mean"]).round(1)); print("articles per window", np.percentile([len(w["articles"]) for w in wins], [0, 50, 100]))


def texts(folder):
    """id -> headline and first words, as shown to the writer."""
    d = load(folder)
    return {i: f"{t} | {l}" for i, t, l in zip(d.id, d.title, d.lead)}


if __name__ == "__main__":
    main(sys.argv[1])
