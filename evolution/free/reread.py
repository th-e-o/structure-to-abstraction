"""Part 4b of ../topics/PROTOCOL.md: the briefs of the articles study, stored in ../articles/out/readings.json, read by two more models.
Usage: python evolution/free/reread.py --readers MODEL MODEL | python evolution/free/reread.py
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "articles")]
import run as E
import run_articles as A
from free_api import Free

ap = argparse.ArgumentParser(); ap.add_argument("--readers", nargs="*", default=[]); a = ap.parse_args()
wins = json.loads((A.OUT / "windows.json").read_text(encoding="utf-8")); f = HERE / "out/reread.json"
old = [x for x in json.loads((A.OUT / "readings.json").read_text(encoding="utf-8")) if x["writer"] == "luna" and x["cond"] == "articles"]
B = [x for x in old if x["reader"] == "luna"]


def one(j):
    r, x = j; w = wins[x["window"]]; api = Free(r, HERE / "cache" / re.sub(r"\W+", "_", r))
    y = E.R.parse(api.chat(E.READ_SYS, A.read_prompt(w, x["brief"]), f"reread_w{x['window']}_{x['order']}"))
    return dict(writer="luna", reader=r, window=x["window"], cond="articles", order=x["order"], ok=len(y) == len(w["topics"]), answers=y)


if a.readers:
    with ThreadPoolExecutor(4) as ex:
        f.write_text(json.dumps(list(ex.map(one, [(r, x) for r in a.readers for x in B]))), encoding="utf-8")
new = json.loads(f.read_text(encoding="utf-8")); print(len(new), "readings,", sum(not x["ok"] for x in new), "incomplete")
d = A.table([x for x in old + new if x["ok"]], wins); rng = np.random.default_rng(0)
print(d[d.kind.isin(list(A.FLIP))].groupby(["reader", "kind"]).reported.mean().unstack().round(3)); p = d.pivot_table(index=["window", "order", "topic"], columns="reader", values="said", aggfunc="first").dropna()
print(pd.DataFrame({r: {s: (p[r] == p[s]).mean() for s in p} for r in p}).round(2))
T = pd.DataFrame([dict(reader=r, contrast="leaves - enters", **E.test(A.contrasts(d, "luna", r)["B1 articles, leaves - enters"].dropna(), rng)) for r in d.reader.unique()])
T.round(4).to_csv(HERE / "out/reread_tests.csv", index=False); print(T.round(3))
