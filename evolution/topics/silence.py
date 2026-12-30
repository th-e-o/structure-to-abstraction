"""How long must a silence last before a topic can be said to have left the news? Global Voices, a source not used to set the methods.
Usage: python evolution/topics/silence.py /folder
"""
import sys

import numpy as np
import pandas as pd

import choose as C
from find_topics import GUARD, T0, W, load

rows = []
d = load(sys.argv[1]); d = d[d.source_id == "globalvoices"].reset_index(drop=True)
for days in (7, 14):
    p = ((d.t - T0).dt.days // days).values; vol = np.bincount(p)
    for st in range(GUARD, len(vol) - W - GUARD + 1, W):
        if vol[st:st + W + GUARD].min() < 20:
            continue
        m = (p >= st - GUARD) & (p < st + W); y = d[m].reset_index(drop=True); after = d[(p >= st + W) & (p < st + W + GUARD)]
        for x in C.candidates(y, p[m] - st + GUARD, vol[st - GUARD:st + W]):
            s = x["s"][GUARD:]
            if (s > 0).sum() >= 3 and s[:3].sum() >= 4 and s[-1] == 0:                       # an established topic, silent when the window closes
                quiet = int(W - 1 - np.max(np.where(s > 0)[0]))
                rows.append(dict(days=days, start=st, topic=x["name"], silence=min(quiet, 5), articles=int(s.sum()), back=int(sum(x["name"] in z for z in after.names))))
e = pd.DataFrame(rows); e.to_csv(C.OUT / "silence.csv", index=False)
e["any"], e["returns"] = e.back >= 1, e.back >= 2
print(e.groupby(["days", "silence"])[["any", "returns"]].mean().round(2).join(e.groupby(["days", "silence"]).size().rename("n")))
