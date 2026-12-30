"""Part 7: where the changes of the editors are lost in part 6. No call. Usage: python evolution/topics/why.py /folder"""
import json
import re
import sys

import numpy as np
import pandas as pd

import choose as C
from brief import SAID

out = C.OUT / "part6"; R = [x for x in json.loads((out / "brief_readings.json").read_text(encoding="utf-8")) if x["cond"] in ("named", "editors")]
T = {w["start"]: w for w in json.loads((out / "brief_topics.json").read_text(encoding="utf-8"))}; rows = []
for part in ("dev", "test"):
    for st, y, q, vol, ref, _ in C.windows(sys.argv[1], 14, part):
        if st not in T:
            continue
        inw = np.asarray(q) >= C.GUARD; text = [f"{t} | {l}" for t, l in zip(y.title, y.lead)]
        find = lambda n: {i for i, t in enumerate(text) if inw[i] and re.search(rf"\b{re.escape(n)}\b", t, re.I)}
        L = [(find(s.split(": ")[0]), "enters" if ": enters" in s else "leaves" if ": leaves" in s else None) for s in T[st]["lists"]["named"]]
        names = [t["name"] for t in T[st]["topics"]]
        for r in ref:
            if not r["kind"]:
                continue
            m = [k for a, k in L if a and len(a & r["set"]) / len(a | r["set"]) >= .3]; own = find(re.sub(r"\s*\(.*|,.*", "", r["name"]))
            row = dict(start=st, name=r["name"], where="right direction" if r["kind"] in m else "other direction" if m else "not in the list",
                       written=len(own & r["set"]) >= len(r["set"]) / 2, size=len(r["set"]))
            for x in R:
                if x["start"] == st:
                    s = SAID.get(str(x["answers"].get(str(names.index(r["name"]) + 1), "none")).lower(), "other"); row[f"{x['cond']}_{x['reader']}"] = s in (r["kind"], "both")
            rows.append(row)
d = pd.DataFrame(rows); d.to_csv(out / "why.csv", index=False); v = [c for c in d if c.startswith(("named", "editors"))]; d[v] = d[v].astype(float)
for g in ("where", "written"):
    print(d.groupby(g)[v].mean().round(2).assign(n=d.groupby(g).size()))
print(pd.crosstab(d["where"], d.written)); print("articles per change", d["size"].describe().round(1).to_dict()); print(d[d["where"] == "not in the list"].sample(14, random_state=0)[["name", "size", "written"]].to_string())
